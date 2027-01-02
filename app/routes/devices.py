"""The devices and the remote: app/devices/ over HTTP and MCP.

Anyone signed in, whichever instance their account is in, may use the remote,
and add, pair, rename and forget devices. A viewer changes nothing. No route
ever answers a pairing key.

A device that is asleep, unplugged or refuses answers 409 with what it said:
the request was fine, the device was not up to it."""
from __future__ import annotations

import binascii
from base64 import b64decode
from contextlib import suppress
from typing import Annotated , Any , ClassVar , Literal

from msgspec import Meta
from starlette.requests import Request
from starlette.responses import Response

from app.apidocs import PATH , QUERY , SESSION_ONLY , Reply , route
from app.apidocs import Request as RequestType
from app.core.db import BUCKET_DEVICES , BUCKET_SCHEDULES , BUCKET_USERS , Record , Store
from app.core.logs import KIND_ADMIN
from app.core.security import Guard , actor_from , binding_from , manager_from , scope_from
from app.devices import apple , disney , siri , up_next
from app.devices.driver import Found , blank_state
from app.devices.headphones import KIND_HEADPHONES
from app.devices.driver import DeviceError , NotConnectedError , NotSupportedError
from app.devices.hub import CALL_SECONDS , OFFLINE , SLOW_SECONDS , Hub , Link , driver_for , walk_seconds
from app.models import RestoreError , automations , house , schedules
from app.models import devices as models
from app.models.house import HouseError , StaleRecordError
from app.routes.admin import OkReply
from app.routes.helpers import DateTime , Refused , get_config , get_store , not_found , restore_refusal
from app.routes.logs import audit
from app.routes.mcp_tools import devices_on

NO_SUCH_DEVICE = "no such device"
NEEDS = "Answers 409, with the reason, when the device is asleep, out of reach or cannot do it right now."
ARTWORK_TYPES = ( "image/jpeg" , "image/png" , "image/webp" )
# What a seek may ask for: a day is longer than anything there is to play.
POSITION_MAX = 24 * 60 * 60
QUEUE_MAX = 20
SIRI_TEXT_MAX = siri.TEXT_MAX
# In base64, 4 characters for 3 bytes.
SIRI_SOUND_MAX = siri.RATE * 2 * siri.SECONDS_MAX // 3 * 4

Button = Literal[
	"up" , "down" , "left" , "right" , "select" , "menu" , "home" , "top_menu" , "play" , "pause" , "play_pause" , "stop" , "next" , "previous" ,
	"skip_forward" , "skip_backward" , "volume_up" , "volume_down" , "mute" , "channel_up" , "channel_down" , "screensaver" , "guide" , "control_center" ,
]
Action = Literal[ "tap" , "double" , "hold" ]
Protocol = Literal[ "airplay" , "companion" ]
Kind = Literal[ "apple_tv" , "homepod" ]


def hub_of( request: Request ) -> Hub:
	return request.app.state.devices


def has_devices( request: Request ) -> bool:
	"""Whether the devices are on, and somebody is signed in: there is one
	house, and every account of every instance shares it."""
	return get_config( request ).devices.enabled and scope_from( request ) is not None and hub_of( request ).scope() != ""


def house_store( request: Request ) -> Store:
	"""The database the house is kept in, whichever instance the request is
	in. Only for the house's own records: everything else an instance has
	stays behind get_store. Given back when the request ends."""
	scope , bound = hub_of( request ).scope() , binding_from( request )
	if bound is None or bound.store is None or not scope:
		raise Refused( 404 , "not found" )
	if bound.scope == scope:
		return get_store( request )
	store , release = manager_from( request ).acquire( scope )
	bound.releases.append( release )
	return store


class RequireDevices( Guard ):
	"""Makes every device route answer 404 while devices.enabled is off, and
	to anyone signed out."""

	statuses = ( 404 , )

	def refuse( self , request: Request ) -> Response | None:
		return None if has_devices( request ) else not_found( "not found" )


def device_or_404( request: Request , device_id: str ) -> Record:
	record = house.get( house_store( request ) , BUCKET_DEVICES , device_id )
	if record is None:
		raise Refused( 404 , NO_SUCH_DEVICE )
	return record


def refusal( error: Exception ) -> Refused:
	"""What the models and the devices say no with, as a status."""
	if isinstance( error , ( DeviceError , StaleRecordError , models.AlreadyAddedError ) ):
		return Refused( 409 , str( error ) )
	return Refused( 400 , str( error ) )


# ---------------------------------------------------------------------------
# what a device looks like
# ---------------------------------------------------------------------------


class AppName( Reply ):
	"""An app on an Apple TV."""

	api_name: ClassVar[ str ] = "App"
	id: str
	name: str


class Playing( Reply ):
	"""What is on. position was right at position_at: while it plays, add the
	time since."""

	api_name: ClassVar[ str ] = "Playing"
	state: Literal[ "playing" , "paused" , "idle" ]
	title: str
	artist: str
	album: str
	series: str
	season: int | None
	episode: int | None
	media: Annotated[ str , Meta( description="video, music, tv, or empty when the app does not say." ) ]
	total: Annotated[ float | None , Meta( description="Seconds in all." ) ]
	position: Annotated[ float | None , Meta( description="Seconds in." ) ]
	position_at: DateTime
	artwork_id: Annotated[ str , Meta( description="Changes when the picture does." ) ]
	collection: Annotated[ str , Meta( description="The name of the playlist, album or station it is played from. Empty when the app does not say." ) ]
	collection_kind: Annotated[ Literal[ "playlist" , "album" , "station" , "artist" , "" ] , Meta( description="What collection is, or empty." ) ]
	queue_index: Annotated[ int | None , Meta( description="Its place in the queue, from 0." ) ]
	queue_total: Annotated[ int | None , Meta( description="How many are in the queue." ) ]
	shuffle: bool
	speed: Annotated[ int , Meta( description="1, or how fast it winds forward, or backward below 0." ) ]
	repeat: Annotated[ Literal[ "one" , "all" , "" ] , Meta( description="Empty when it does not repeat." ) ]


class Device( Reply ):
	"""A device and everything known about it right now."""

	api_name: ClassVar[ str ] = "Device"
	id: str
	name: str
	kind: Kind
	model: str
	address: str
	manual: Annotated[ bool , Meta( description="Added by address: a new address is not found by itself." ) ]
	version: int
	paired: Annotated[ list[ str ] , Meta( description="The protocols it has been paired for." ) ]
	unpaired: Annotated[ list[ str ] , Meta( description="The protocols it still could be: airplay is the remote, companion is apps and typing." ) ]
	status: Literal[ "connected" , "connecting" , "offline" , "unpaired" ]
	error: str
	system: Annotated[ str , Meta( description="Its software version, once it has been connected to." ) ]
	power: Annotated[ bool | None , Meta( description="null when it does not say." ) ]
	volume: Annotated[ float | None , Meta( description="0 to 100, or null until it says." ) ]
	headphones: Annotated[ list[ str ] , Meta( description="Headphones connected to it right now." ) ]
	outputs: Annotated[ list[ str ] , Meta( description="Everything it plays through." ) ]
	playing: Playing | None
	group: Annotated[ str , Meta( description="Devices with the same one play the same sound together. Empty when it does not say." ) ]
	app: Annotated[ AppName | None , Meta( description="The one that plays, or played last." ) ]
	front: Annotated[ AppName | None , Meta( description="The one on the screen, Home (com.apple.HeadBoard) among them. null while the TV is off, and until another app has come there since the connection was made." ) ]
	scene: Annotated[ str , Meta( description="Changes with the title whose people and songs GET /api/devices/{device_id}/scene has. Empty when there are none." ) ]
	typing: Annotated[ bool , Meta( description="A text field is open on the screen." ) ]
	can: Annotated[ list[ str ] , Meta( description="What works right now: button names, and set_volume, speakers, shuffle, captions, audio_language, scan, reduce_loud_sounds, appearance, enhance_dialogue, noise_control, seek, turn_on, turn_off, apps, launch, up_next, type, artwork." ) ]
	favorites: list[ AppName ]
	disney_profile: Annotated[ int , Meta( description="Which profile, counted from the left, is chosen when Disney+ asks who is watching after a link. 0 leaves that to a person." ) ]
	soft_sleep: Annotated[ bool , Meta( description="Whether its sleep timer fades the sound out before switching it off." ) ]
	sleep_at: Annotated[ DateTime | None , Meta( description="When its sleep timer runs out." ) ]


def _app_names( record: Record ) -> dict[ str , str ]:
	return { each[ "id" ]: each[ "name" ] for each in record[ "apps" ] }


def _group( request: Request , record: Record ) -> str:
	found = hub_of( request ).discovery.current( record[ "identifier" ] , record[ "group_id" ] )
	return found.playing_with if found is not None and found.present else ""


def row( request: Request , record: Record , timers: dict[ str , str ] ) -> Device:
	"""Picks the fields by hand, so the sealed keys cannot reach a response by
	way of a change to the record."""
	link = hub_of( request ).links.get( record[ "id" ] )
	state = link.state if link is not None and link.connection is not None else blank_state()
	names = _app_names( record )
	playing = state[ "playing" ]
	app , front = state[ "app" ] , state[ "front" ]
	return Device(
		id=record[ "id" ] , name=record[ "name" ] , kind=record[ "kind" ] , model=record[ "model" ] ,
		address=link.address() if link is not None else record[ "address" ] ,
		manual=record[ "manual" ] , version=record[ "version" ] , paired=record[ "paired" ] ,
		unpaired=[ each for each in driver_for( record[ "kind" ] ).protocols( record[ "kind" ] ) if each not in record[ "paired" ] ] ,
		status=link.status if link is not None else OFFLINE ,  # type: ignore[arg-type]
		error=link.error if link is not None else "" ,
		system=link.info.get( "version" , "" ) if link is not None else "" ,
		power=state[ "power" ] , volume=state[ "volume" ] ,
		headphones=[ each[ "name" ] for each in link.headphones() ] if link is not None and link.connection is not None else [] ,
		outputs=[ each[ "name" ] for each in state[ "outputs" ] ] ,
		playing=Playing( ** playing ) if playing else None ,
		group=_group( request , record ) ,
		app=AppName( id=app[ "id" ] , name=app[ "name" ] ) if app else None ,
		front=AppName( id=front , name=apple.SYSTEM_APPS.get( front ) or names.get( front ) or ( app[ "name" ] if app and app[ "id" ] == front else front ) ) if front and state[ "power" ] is not False else None ,
		scene=state[ "scene" ] , typing=state[ "typing" ] , can=state[ "can" ] ,
		favorites=[ AppName( id=each , name=names.get( each , each ) ) for each in record[ "favorites" ] ] ,
		disney_profile=record.get( "disney_profile" ) or 0 ,
		soft_sleep=bool( record.get( "soft_sleep" ) ) ,
		sleep_at=timers.get( record[ "id" ] ) ,
	)


def _timers( request: Request ) -> dict[ str , str ]:
	return { each[ "device_id" ]: each[ "next_at" ] for each in house.listed( house_store( request ) , BUCKET_SCHEDULES ) if each[ "sleep" ] and each[ "next_at" ] }


def _one( request: Request , device_id: str ) -> Device:
	return row( request , device_or_404( request , device_id ) , _timers( request ) )


def _resync( request: Request ) -> None:
	"""Have the connections follow an edit. With nothing running there is
	nothing to follow: the next start reads the database."""
	hub = hub_of( request )
	with suppress( DeviceError ):
		hub.call( hub.sync )


class DevicePath( RequestType ):
	device_id: Annotated[ str , PATH , Meta( description="The device's id, from GET /api/devices (devices_list over MCP)." ) ]


class DeviceList( Reply ):
	devices: list[ Device ]


@route(
	"GET /api/devices" , summary="The devices and what they are doing" ,
	tag="Devices" , feature="devices" ,
	description="Every device added, with its state as it is now. Watch the devices topic of GET /api/changes to hear when to ask again." ,
	mcp="devices_list" , read_only=True , enabled=devices_on ,
)
def list_devices( request: Request ) -> DeviceList:
	timers = _timers( request )
	return DeviceList( devices=[ row( request , record , timers ) for record in house.listed( house_store( request ) , BUCKET_DEVICES ) ] )


@route(
	"GET /api/devices/{device_id}" , summary="One device" ,
	tag="Devices" , feature="devices" , description="The same as its entry in GET /api/devices." ,
	mcp="device_get" , read_only=True , enabled=devices_on ,
)
def get_device( request: Request , body: DevicePath ) -> Device:
	return _one( request , body.device_id )


class GetArtwork( DevicePath ):
	v: Annotated[ str , QUERY , Meta( description="The artwork_id it is for. Not read: a new one makes a browser ask again." ) ] = ""


@route(
	"GET /api/devices/{device_id}/artwork" , summary="The picture of what is playing" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) , reply_type="application/octet-stream" ,
	reply_description="A JPEG, PNG or WebP picture" ,
	mcp_http="A picture: its bytes do not belong in an MCP message. GET it with the same key." ,
)
def get_artwork( request: Request , body: GetArtwork ) -> Response:
	device_or_404( request , body.device_id )
	hub = hub_of( request )
	try:
		found = hub.call( lambda: hub.connection( body.device_id ).artwork() )
	except DeviceError as error:
		raise refusal( error ) from None
	if found is None or found[ 1 ] not in ARTWORK_TYPES:
		raise Refused( 404 , "no picture" )
	return Response( found[ 0 ] , media_type=found[ 1 ] )


class Queued( Reply ):
	"""A song that is up next."""

	api_name: ClassVar[ str ] = "Queued"
	title: str
	artist: str
	album: str


class QueueReply( Reply ):
	queue: list[ Queued ]


@route(
	"GET /api/devices/{device_id}/queue" , summary="What plays next" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) ,
	description="The next songs, up to 20, without the one that plays now. Empty when the app keeps no queue. A HomePod playing for an Apple TV does not know it: ask the TV. " + NEEDS ,
	mcp="device_queue" , read_only=True , enabled=devices_on ,
)
def get_queue( request: Request , body: DevicePath ) -> QueueReply:
	device_or_404( request , body.device_id )
	hub = hub_of( request )
	try:
		found = hub.call( lambda: hub.connection( body.device_id ).queue( QUEUE_MAX ) )
	except DeviceError as error:
		raise refusal( error ) from None
	return QueueReply( queue=[ Queued( ** each ) for each in found ] )


class UpNext( Reply ):
	"""One entry of the Apple TV app's Up Next list."""

	api_name: ClassVar[ str ] = "UpNext"
	id: str
	title: Annotated[ str , Meta( description="The movie, or the show an episode is from." ) ]
	kind: Annotated[ str , Meta( description="movie, episode, show, or empty when the TV does not say." ) ]
	season: int | None
	episode: int | None
	reason: Annotated[ str , Meta( description="Why it is listed, in the TV's own words, such as Continue, Next Episode or In Watchlist." ) ]
	progress: Annotated[ float | None , Meta( description="How much was watched, from 0 to 1." ) ]
	left: Annotated[ int | None , Meta( description="Seconds left to watch." ) ]
	link: Annotated[ str , Meta( description="What opens it: send it to POST /api/devices/{device_id}/launch as app (device_launch over MCP)." ) ]
	plays: Annotated[ bool , Meta( description="The link plays it, from where it was left. Otherwise it opens its page on the TV." ) ]
	picture: Annotated[ bool , Meta( description="GET /api/devices/{device_id}/up-next/{item_id}/picture has one." ) ]


class UpNextReply( Reply ):
	items: list[ UpNext ]
	after: Annotated[ str , Meta( description="Send it to get the next page. Empty on the last one." ) ]


class GetUpNext( DevicePath ):
	after: Annotated[ str , QUERY , Meta( description="From the page before. Left out: the first page." ) ] = ""


@route(
	"GET /api/devices/{device_id}/up-next" , summary="Up Next on an Apple TV" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) ,
	description="The Up Next list of its Apple TV app, in the TV's order, about 15 at a time: shows and movies from every app that shares what is watched. A streaming app may ask who is watching before it plays. Needs the companion pairing. " + NEEDS ,
	mcp="device_up_next" , read_only=True , enabled=devices_on ,
)
def get_up_next( request: Request , body: GetUpNext ) -> UpNextReply:
	device_or_404( request , body.device_id )
	if body.after and not up_next.TOKEN.fullmatch( body.after ):
		raise Refused( 400 , "after must come from the page before" )
	hub = hub_of( request )
	try:
		items , after = hub.call( lambda: hub.connection( body.device_id ).up_next( body.after ) )
	except DeviceError as error:
		raise refusal( error ) from None
	return UpNextReply( items=[ UpNext( ** each ) for each in items ] , after=after )


class GetUpNextPicture( DevicePath ):
	item_id: Annotated[ str , PATH , Meta( description="An entry's id, from GET /api/devices/{device_id}/up-next." ) ]


@route(
	"GET /api/devices/{device_id}/up-next/{item_id}/picture" , summary="The picture of an Up Next entry" ,
	tag="Devices" , feature="devices" , reply_type="application/octet-stream" ,
	errors=( 409 , ) , reply_description="A JPEG, PNG or WebP picture" ,
	mcp_http="A picture: its bytes do not belong in an MCP message. GET it with the same key." ,
)
def get_up_next_picture( request: Request , body: GetUpNextPicture ) -> Response:
	device_or_404( request , body.device_id )
	if not up_next.known( body.item_id ):
		raise Refused( 404 , "no picture" )
	hub = hub_of( request )
	try:
		found = hub.call( lambda: up_next.picture( body.item_id ) )
	except DeviceError as error:
		raise refusal( error ) from None
	if found is None or found[ 1 ] not in ARTWORK_TYPES:
		raise Refused( 404 , "no picture" )
	return Response( found[ 0 ] , media_type=found[ 1 ] )


# ---------------------------------------------------------------------------
# the remote
# ---------------------------------------------------------------------------


def _do( request: Request , device_id: str , work: Any , seconds: float = CALL_SECONDS ) -> None:
	"""One command to one connected device."""
	device_or_404( request , device_id )
	hub = hub_of( request )
	try:
		hub.call( lambda: work( hub.connection( device_id ) ) , seconds )
	except DeviceError as error:
		raise refusal( error ) from None


class Press( DevicePath ):
	button: Button
	action: Annotated[ Action , Meta( description="Default tap. double and hold work for the arrows, select, menu and home." ) ] = "tap"


@route(
	"POST /api/devices/{device_id}/press" , summary="Press a button" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) , description=NEEDS ,
	mcp="device_press" , enabled=devices_on ,
)
def press( request: Request , body: Press ) -> OkReply:
	if body.action != "tap" and body.button not in apple.HOLDABLE:
		raise Refused( 400 , "that button can only be pressed once" )
	link = hub_of( request ).links.get( body.device_id )
	if link is not None:
		if body.button in ( "volume_up" , "volume_down" , "mute" ):
			link.stop_fade()
		else:
			link.touched()
	_do( request , body.device_id , lambda connection: connection.press( body.button , body.action ) )
	return OkReply( ok=True )


class SetVolume( DevicePath ):
	level: Annotated[ float , Meta( ge=0 , le=100 , description="0 to 100." , extra={ "error": "level must be 0 to 100" } ) ]
	fade: Annotated[ float , Meta( ge=0 , le=60 , description="Seconds to get there. Default 0: at once. Answers right away; another change to the volume ends it." , extra={ "error": "fade must be 0 to 60" } ) ] = 0


@route(
	"POST /api/devices/{device_id}/volume" , summary="Set the volume" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) ,
	description="To an exact level. Where can has no set_volume, the volume_up and volume_down buttons may still work. " + NEEDS ,
	mcp="device_set_volume" , enabled=devices_on ,
)
def set_volume( request: Request , body: SetVolume ) -> OkReply:
	device_or_404( request , body.device_id )
	hub = hub_of( request )

	async def work() -> None:
		link = hub.link( body.device_id )
		if body.fade:
			if "set_volume" not in link.state[ "can" ]:
				raise NotSupportedError()
			hub.spawn( _fade( link , body.level , body.fade ) )
		else:
			await link.set_volume( body.level )

	try:
		hub.call( work )
	except DeviceError as error:
		raise refusal( error ) from None
	return OkReply( ok=True )


async def _fade( link: Link , level: float , seconds: float ) -> None:
	# The device going away in the middle ends it: nobody waits to be told.
	with suppress( DeviceError ):
		await link.set_volume( level , seconds )


class Speaker( Reply ):
	"""Something an Apple TV can play through."""

	api_name: ClassVar[ str ] = "Speaker"
	id: Annotated[ str , Meta( description="self is the TV's own sound." ) ]
	name: str
	on: bool
	headphones: Annotated[ bool , Meta( description="They play alone: with nothing else, and not with the TV's own sound." ) ]


class SpeakerList( Reply ):
	speakers: list[ Speaker ]


def _speakers( hub: Hub , device_id: str ) -> SpeakerList:
	return SpeakerList( speakers=[ Speaker( id=each[ "id" ] , name=each[ "name" ] , on=each[ "on" ] , headphones=each[ "kind" ] == KIND_HEADPHONES ) for each in hub.link( device_id ).speakers() ] )


@route(
	"GET /api/devices/{device_id}/speakers" , summary="What an Apple TV can play through" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) , description="Its own sound, the headphones it knows, the HomePods on the network, and the other Apple TVs. " + NEEDS ,
	mcp="device_speakers_list" , enabled=devices_on ,
)
def list_speakers( request: Request , body: DevicePath ) -> SpeakerList:
	device_or_404( request , body.device_id )
	try:
		return _speakers( hub_of( request ) , body.device_id )
	except DeviceError as error:
		raise refusal( error ) from None


class SetSpeakers( DevicePath ):
	speakers: Annotated[ list[ str ] , Meta( min_length=1 , max_length=16 , description="Their ids: these and nothing else. homepods stands for every HomePod in the house, everywhere for those and every Apple TV. Headphones go by their Bluetooth address, alone, and need not be in the list." , extra={ "error": "choose 1 to 16 speakers" } ) ]


@route(
	"POST /api/devices/{device_id}/speakers" , summary="Choose what an Apple TV plays through" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) , description=NEEDS ,
	mcp="device_set_speakers" , enabled=devices_on ,
)
def set_speakers( request: Request , body: SetSpeakers ) -> SpeakerList:
	device_or_404( request , body.device_id )
	hub = hub_of( request )
	try:
		hub.call( lambda: hub.link( body.device_id ).set_speakers( body.speakers ) )
		return _speakers( hub , body.device_id )
	except DeviceError as error:
		raise refusal( error ) from None


class SetPower( DevicePath ):
	on: bool


@route(
	"POST /api/devices/{device_id}/power" , summary="Switch it on or off" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) , description="Apple TVs only: a HomePod has no off. " + NEEDS ,
	mcp="device_set_power" , enabled=devices_on ,
)
def set_power( request: Request , body: SetPower ) -> OkReply:
	link = hub_of( request ).links.get( body.device_id )
	if link is not None:
		link.touched()
	_do( request , body.device_id , lambda connection: connection.set_power( body.on ) )
	return OkReply( ok=True )


class SetShuffle( DevicePath ):
	on: bool


@route(
	"POST /api/devices/{device_id}/shuffle" , summary="Shuffle on or off" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) , description="For the playlist or album that plays, where can has shuffle. " + NEEDS ,
	mcp="device_set_shuffle" , enabled=devices_on ,
)
def set_shuffle( request: Request , body: SetShuffle ) -> OkReply:
	_do( request , body.device_id , lambda connection: connection.set_shuffle( body.on ) )
	return OkReply( ok=True )


CaptionSetting = Annotated[ Literal[ "on" , "off" , "auto" ] , Meta( description="off still shows the captions a film forces, such as for another language. auto leaves it to the TV." ) ]


class Captions( Reply ):
	"""Whether an Apple TV shows captions."""

	api_name: ClassVar[ str ] = "Captions"
	setting: CaptionSetting


@route(
	"GET /api/devices/{device_id}/captions" , summary="Whether captions show" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) ,
	description="The Apple TV's own setting, for every app that follows it. Where can has captions. " + NEEDS ,
	mcp="device_captions" , read_only=True , enabled=devices_on ,
)
def get_captions( request: Request , body: DevicePath ) -> Captions:
	device_or_404( request , body.device_id )
	hub = hub_of( request )
	try:
		return Captions( setting=hub.call( lambda: hub.connection( body.device_id ).captions() ) )
	except DeviceError as error:
		raise refusal( error ) from None


class SetCaptions( DevicePath ):
	setting: CaptionSetting


@route(
	"POST /api/devices/{device_id}/captions" , summary="Captions on, off or automatic" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) ,
	description="Changes the Apple TV's own setting, and the captions of what plays now where its app allows it. Where can has captions. " + NEEDS ,
	mcp="device_set_captions" , enabled=devices_on ,
)
def set_captions( request: Request , body: SetCaptions ) -> OkReply:
	_do( request , body.device_id , lambda connection: connection.set_captions( body.setting ) )
	return OkReply( ok=True )


class SceneEntry( Reply ):
	"""A person or a song, and when it is there."""

	api_name: ClassVar[ str ] = "SceneEntry"
	id: str
	name: str
	detail: Annotated[ str , Meta( description="Who the person plays, or who the song is by." ) ]
	link: Annotated[ str , Meta( description="Its page at Apple, or empty. A song's can be given to POST /api/devices/{device_id}/launch." ) ]
	picture: Annotated[ bool , Meta( description="GET /api/devices/{device_id}/up-next/{item_id}/picture has one." ) ]
	times: Annotated[ list[ tuple[ float , float ] ] , Meta( description="From and to, in seconds from the start of the title." ) ]


class SceneInfo( Reply ):
	"""The people and songs of the title that plays. Compare times with the
	position of playing to know who is there now."""

	api_name: ClassVar[ str ] = "SceneInfo"
	title: str
	episode_title: str
	season: int | None
	episode: int | None
	people: list[ SceneEntry ]
	songs: list[ SceneEntry ]


@route(
	"GET /api/devices/{device_id}/scene" , summary="Who and which songs are in what plays" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) ,
	description="The whole title, with the times each person is on the screen and each song is heard. Only for what Apple's own player shows, and only titles Apple has this for: where scene of the device is not empty. " + NEEDS ,
	mcp="device_scene" , read_only=True , enabled=devices_on ,
)
def get_scene( request: Request , body: DevicePath ) -> SceneInfo:
	device_or_404( request , body.device_id )
	try:
		found = hub_of( request ).connection( body.device_id ).scene()
	except DeviceError as error:
		raise refusal( error ) from None
	if found is None:
		raise Refused( 409 , "nothing is known of the people and songs in what plays" )
	return SceneInfo( ** { ** found , "people": [ SceneEntry( ** each ) for each in found[ "people" ] ] , "songs": [ SceneEntry( ** each ) for each in found[ "songs" ] ] } )


class AudioLanguage( Reply ):
	"""One of the languages what plays can be heard in."""

	api_name: ClassVar[ str ] = "AudioLanguage"
	id: Annotated[ str , Meta( description="For choosing it while the same title plays." ) ]
	language: Annotated[ str , Meta( description="Its tag, such as en or nl-BE. Two can have the same one, such as a described one." ) ]
	name: str
	on: bool


class AudioLanguages( Reply ):
	"""Empty when the app that plays does not say."""

	api_name: ClassVar[ str ] = "AudioLanguages"
	languages: list[ AudioLanguage ]


@route(
	"GET /api/devices/{device_id}/audio-languages" , summary="The languages what plays can be heard in" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) ,
	description="Where can has audio_language. " + NEEDS ,
	mcp="device_audio_languages" , read_only=True , enabled=devices_on ,
)
def get_audio_languages( request: Request , body: DevicePath ) -> AudioLanguages:
	device_or_404( request , body.device_id )
	hub = hub_of( request )
	try:
		return AudioLanguages( languages=[ AudioLanguage( ** each ) for each in hub.call( lambda: hub.connection( body.device_id ).sounds() ) ] )
	except DeviceError as error:
		raise refusal( error ) from None


class SetAudioLanguage( DevicePath ):
	id: Annotated[ str , Meta( min_length=1 , max_length=40 , description="From GET /api/devices/{device_id}/audio-languages." ) ]


@route(
	"POST /api/devices/{device_id}/audio-language" , summary="Hear what plays in another language" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) ,
	description="For the title that plays now. Where can has audio_language. " + NEEDS ,
	mcp="device_set_audio_language" , enabled=devices_on ,
)
def set_audio_language( request: Request , body: SetAudioLanguage ) -> OkReply:
	_do( request , body.device_id , lambda connection: connection.set_sound( body.id ) )
	return OkReply( ok=True )


class Scan( DevicePath ):
	speed: Annotated[ Literal[ -96 , -48 , -24 , -8 , 1 , 8 , 24 , 48 , 96 ] , Meta( description="Times as fast as playing, backward below 0. 1 plays on from there." ) ]


@route(
	"POST /api/devices/{device_id}/scan" , summary="Fast forward or rewind" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) ,
	description="It goes on until speed 1 is sent. Where can has scan, which is in Apple's TV app and Tubi: no app was seen to offer other speeds. " + NEEDS ,
	mcp="device_scan" , enabled=devices_on ,
)
def scan( request: Request , body: Scan ) -> OkReply:
	_do( request , body.device_id , lambda connection: connection.scan( body.speed ) )
	return OkReply( ok=True )


class SetReduceLoudSounds( DevicePath ):
	on: bool


@route(
	"POST /api/devices/{device_id}/reduce-loud-sounds" , summary="Reduce Loud Sounds on or off" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) ,
	description="The Apple TV's own setting. It works in Disney+ and Peacock too, whose players do not show it; other apps with a player of their own may not follow it. Where can has reduce_loud_sounds. The TV never says whether it is on, so there is no way to ask. " + NEEDS ,
	mcp="device_set_reduce_loud_sounds" , enabled=devices_on ,
)
def set_reduce_loud_sounds( request: Request , body: SetReduceLoudSounds ) -> OkReply:
	_do( request , body.device_id , lambda connection: connection.set_reduce_loud_sounds( body.on ) )
	return OkReply( ok=True )


class SetAppearance( DevicePath ):
	mode: Literal[ "light" , "dark" ]


@route(
	"POST /api/devices/{device_id}/appearance" , summary="Light or dark mode" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) ,
	description="The Apple TV's own setting, which its apps follow where they have both. Where can has appearance. The TV never says which one is set, so there is no way to ask. " + NEEDS ,
	mcp="device_set_appearance" , enabled=devices_on ,
)
def set_appearance( request: Request , body: SetAppearance ) -> OkReply:
	_do( request , body.device_id , lambda connection: connection.set_appearance( body.mode == "light" ) )
	return OkReply( ok=True )


class SetEnhanceDialogue( DevicePath ):
	level: Annotated[ Literal[ "enhance_more" , "enhance" , "off" ] , Meta( description="In Prime Video: High, Medium and Off." ) ]


@route(
	"POST /api/devices/{device_id}/enhance-dialogue" , summary="Set Enhance Dialogue" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) ,
	description="Presses the remote's buttons through the sound menu of what plays, as there is no command for it: the answer comes after 10 to 17 seconds, or 6 more right after another press, and nothing else should press buttons on that TV meanwhile. Where can has enhance_dialogue, which is while a film or show plays in Apple's TV app, Tubi or Prime Video. In Prime Video it sets Dialogue Boost: enhance_more is High there, and enhance is Medium. Use it only for one that has the option in its sound menu, which the TV does not say: with any other, or during an ad, the presses choose something else there. " + NEEDS ,
	mcp="device_set_enhance_dialogue" , enabled=devices_on ,
)
def set_enhance_dialogue( request: Request , body: SetEnhanceDialogue ) -> OkReply:
	device_or_404( request , body.device_id )
	hub = hub_of( request )
	try:
		hub.call( lambda: hub.link( body.device_id ).enhance_dialogue( body.level ) , SLOW_SECONDS )
	except DeviceError as error:
		raise refusal( error ) from None
	return OkReply( ok=True )


class SetNoiseControl( DevicePath ):
	mode: Literal[ "noise_cancellation" , "transparency" , "automatic" , "off" ]


@route(
	"POST /api/devices/{device_id}/noise-control" , summary="Noise control of the AirPods connected to it" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) ,
	description="Where can has noise_control, which is while AirPods are connected to the Apple TV. The TV never says which mode is on, so there is no way to ask. " + NEEDS ,
	mcp="device_set_noise_control" , enabled=devices_on ,
)
def set_noise_control( request: Request , body: SetNoiseControl ) -> OkReply:
	_do( request , body.device_id , lambda connection: connection.set_noise_control( body.mode ) )
	return OkReply( ok=True )


@route(
	"POST /api/devices/{device_id}/close-apps" , summary="Close every app on an Apple TV" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) ,
	description="In the app switcher, as a person does it, so what plays stops and the remote is busy meanwhile. Answers when none is left, about 9 seconds for every 3 apps. " + NEEDS ,
	mcp="device_close_apps" , enabled=devices_on ,
)
def close_apps( request: Request , body: DevicePath ) -> OkReply:
	_do( request , body.device_id , lambda connection: connection.close_all() , apple.CLOSE_SECONDS )
	return OkReply( ok=True )


class AskSiri( DevicePath ):
	text: Annotated[ str , Meta( max_length=SIRI_TEXT_MAX , description="What to ask, such as: Play Yesterday by The Beatles. It is typed when Type to Siri is on in the TV's settings. Otherwise the server speaks it, in English." , extra={ "error": f"text must be at most {SIRI_TEXT_MAX} characters" } ) ] = ""
	sound: Annotated[ str , Meta( max_length=SIRI_SOUND_MAX , description="In place of text, a recording: 16-bit little-endian mono samples at 16000 a second, in base64, 15 seconds at most. Not taken while Type to Siri is on." , extra={ "error": "sound must be at most 15 seconds" } ) ] = ""


@route(
	"POST /api/devices/{device_id}/siri" , summary="Ask the Siri of an Apple TV" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) ,
	description="Answers once it is said or typed. What Siri makes of it is on the TV's screen and does not come back. The recording is not kept. " + NEEDS ,
	mcp="device_ask_siri" , enabled=devices_on ,
)
def ask_siri( request: Request , body: AskSiri ) -> OkReply:
	if bool( body.text.strip() ) == bool( body.sound ):
		raise Refused( 400 , "give either text or sound" )
	device_or_404( request , body.device_id )
	try:
		samples = b64decode( body.sound , validate=True ) if body.sound else siri.speak( body.text )
		packets = siri.encode( samples[ :siri.RATE * 2 * siri.SECONDS_MAX ] )
	except binascii.Error:
		raise Refused( 400 , "sound must be base64" ) from None
	except DeviceError as error:
		raise refusal( error ) from None
	_do( request , body.device_id , lambda connection: connection.ask_siri( packets , body.text.strip() ) , CALL_SECONDS + siri.SECONDS_MAX )
	return OkReply( ok=True )


class Seek( DevicePath ):
	position: Annotated[ int , Meta( ge=0 , le=POSITION_MAX , description="Seconds from the start." , extra={ "error": "position must be 0 or more seconds" } ) ]


@route(
	"POST /api/devices/{device_id}/seek" , summary="Go to a moment in what is playing" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) , description=NEEDS ,
	mcp="device_seek" , enabled=devices_on ,
)
def seek( request: Request , body: Seek ) -> OkReply:
	_do( request , body.device_id , lambda connection: connection.seek( body.position ) )
	return OkReply( ok=True )


class ListApps( DevicePath ):
	refresh: Annotated[ bool , QUERY , Meta( description="Ask the device again rather than answer with the list it gave last." ) ] = False


class AppList( Reply ):
	apps: list[ AppName ]


@route(
	"GET /api/devices/{device_id}/apps" , summary="The apps on an Apple TV" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) ,
	description="Needs the companion pairing. The list is kept, so it is there while the device sleeps." ,
	mcp="device_apps" , read_only=True , enabled=devices_on ,
)
def list_apps( request: Request , body: ListApps ) -> AppList:
	record = device_or_404( request , body.device_id )
	apps = record[ "apps" ]
	if body.refresh or not apps:
		hub = hub_of( request )
		try:
			apps = hub.call( lambda: hub.connection( body.device_id ).apps() )
		except DeviceError as error:
			raise refusal( error ) from None
		models.keep_apps( house_store( request ) , body.device_id , apps )
	return AppList( apps=[ AppName( id=each[ "id" ] , name=each[ "name" ] ) for each in apps ] )


class Launch( DevicePath ):
	app: Annotated[ str , Meta( description="An app's id, from GET /api/devices/{device_id}/apps, or a link an app opens (https://www.youtube.com/watch?v=..., https://music.apple.com/..., or an app's own scheme)." ) ]
	speakers: Annotated[ list[ str ] , Meta( max_length=16 , description="Play it through these: ids from GET /api/devices/{device_id}/speakers, homepods for every HomePod in the house, or everywhere for the other Apple TVs too. Left out: wherever its sound goes now." , extra={ "error": "choose at most 16 speakers" } ) ] = []
	shuffle: Annotated[ bool , Meta( description="Shuffle the playlist or album once it plays. Does nothing when the app cannot shuffle." ) ] = False


@route(
	"POST /api/devices/{device_id}/launch" , summary="Open an app or a link" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) , description="Needs the companion pairing. A Twitch channel (https://www.twitch.tv/name) is looked up in Twitch's own search with the remote's buttons and its first result opened, as its app takes no links: the answer comes after about 40 seconds, and nothing else should press buttons on that TV meanwhile. A Spotify link (album, artist, track, playlist, show or episode) is looked up by name in Spotify's search the same way, and its first result played. A TCM film (https://www.tcm.com/watchtcm/titles/ID, from GET /api/tcm/films) is walked to in TCM's list and played, which takes up to a minute and a half. " + NEEDS ,
	mcp="device_launch" , enabled=devices_on ,
)
def launch( request: Request , body: Launch ) -> OkReply:
	try:
		app = models.clean_app( body.app )
	except HouseError as error:
		raise refusal( error ) from None
	device_or_404( request , body.device_id )
	hub = hub_of( request )
	try:
		hub.call( lambda: hub.link( body.device_id ).launch( app , body.speakers , body.shuffle ) , walk_seconds( app ) or SLOW_SECONDS )
	except DeviceError as error:
		raise refusal( error ) from None
	return OkReply( ok=True )


class SetDefaultDevice( RequestType ):
	device_id: Annotated[ str , Meta( description="An Apple TV's id. Empty: the newest one, whichever that is." ) ]


@route(
	"POST /api/account/default-device" , summary="Choose where your links start" ,
	tag="Devices" , feature="devices" , description="The Apple TV picked for you when you open a link. Yours alone: others keep their own. GET /api/me shows it." ,
	mcp="set_default_device" , enabled=devices_on ,
)
def set_default_device( request: Request , body: SetDefaultDevice ) -> OkReply:
	if body.device_id:
		device_or_404( request , body.device_id )
	get_store( request ).update_value( BUCKET_USERS , actor_from( request ).user.id , lambda record: record.update( default_device=body.device_id ) )
	return OkReply( ok=True )


class SetFavorites( DevicePath ):
	apps: Annotated[ list[ str ] , Meta( description="App ids, in the order to show them. Up to 24." ) ]


@route(
	"POST /api/devices/{device_id}/favorites" , summary="Choose the apps shown on the remote" ,
	tag="Devices" , feature="devices" , description="For everyone in the house." ,
	mcp="device_set_favorites" , enabled=devices_on ,
)
def set_favorites( request: Request , body: SetFavorites ) -> Device:
	device_or_404( request , body.device_id )
	try:
		models.set_favorites( house_store( request ) , body.device_id , body.apps )
	except HouseError as error:
		raise refusal( error ) from None
	_resync( request )
	return _one( request , body.device_id )


class SetDisneyProfile( DevicePath ):
	profile: Annotated[ int , Meta( ge=0 , le=disney.MAX_PROFILE , description="1 is the first from the left, up to 7. 0 leaves it to a person." , extra={ "error": "profile must be 0 to 7" } ) ]


@route(
	"POST /api/devices/{device_id}/disney-profile" , summary="Choose the Disney+ profile links use" ,
	tag="Devices" , feature="devices" ,
	description="A closed Disney+ asks who is watching before it plays a link. With a profile set, that is answered by itself, on this device only. An open Disney+ does not ask." ,
	mcp="device_set_disney_profile" , enabled=devices_on ,
)
def set_disney_profile( request: Request , body: SetDisneyProfile ) -> Device:
	device_or_404( request , body.device_id )
	try:
		models.set_disney_profile( house_store( request ) , body.device_id , body.profile )
	except HouseError as error:
		raise refusal( error ) from None
	_resync( request )
	return _one( request , body.device_id )


class SetSoftSleep( DevicePath ):
	on: bool


@route(
	"POST /api/devices/{device_id}/soft-sleep" , summary="Fade the sound at the end of the sleep timer" ,
	tag="Devices" , feature="devices" ,
	description="With it on, what plays on this Apple TV fades out over about a second and pauses, and then the TV is switched off. Off is how every device starts. A HomePod's timer is not changed by it." ,
	mcp="device_set_soft_sleep" , enabled=devices_on ,
)
def set_soft_sleep( request: Request , body: SetSoftSleep ) -> Device:
	device_or_404( request , body.device_id )
	try:
		models.set_soft_sleep( house_store( request ) , body.device_id , body.on )
	except HouseError as error:
		raise refusal( error ) from None
	_resync( request )
	return _one( request , body.device_id )


class TextReply( Reply ):
	text: str


@route(
	"GET /api/devices/{device_id}/text" , summary="What is typed in the open text field" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) , description="Needs the companion pairing, and a text field open on the screen." ,
	mcp="device_get_text" , read_only=True , enabled=devices_on ,
)
def get_text( request: Request , body: DevicePath ) -> TextReply:
	device_or_404( request , body.device_id )
	hub = hub_of( request )
	try:
		return TextReply( text=hub.call( lambda: hub.connection( body.device_id ).text() ) )
	except DeviceError as error:
		raise refusal( error ) from None


class WriteText( DevicePath ):
	text: Annotated[ str , Meta( max_length=1000 , description="Up to 1000 characters." , extra={ "error": "text must be at most 1000 characters" } ) ] = ""
	mode: Annotated[ Literal[ "set" , "append" , "clear" ] , Meta( description="Default set: in place of what is there." ) ] = "set"


@route(
	"POST /api/devices/{device_id}/text" , summary="Type on the device" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) , description="Needs the companion pairing, and a text field open on the screen." ,
	mcp="device_type" , enabled=devices_on ,
)
def write_text( request: Request , body: WriteText ) -> OkReply:
	_do( request , body.device_id , lambda connection: connection.write_text( body.text , body.mode ) )
	return OkReply( ok=True )


class SleepTimer( DevicePath ):
	minutes: Annotated[ int , Meta( ge=0 , le=schedules.SLEEP_MAX_MINUTES , description="From now, up to 720. 0 takes the timer away." , extra={ "error": "minutes must be 0 to 720" } ) ]


@route(
	"POST /api/devices/{device_id}/sleep-timer" , summary="Switch it off in a while" ,
	tag="Devices" , feature="devices" ,
	description="An Apple TV goes to sleep, a HomePod stops playing, within half a minute of the time. One timer per device: a new one replaces it." ,
	mcp="device_sleep_timer" , enabled=devices_on ,
)
def sleep_timer( request: Request , body: SleepTimer ) -> Device:
	device_or_404( request , body.device_id )
	try:
		schedules.sleep_timer( house_store( request ) , body.device_id , body.minutes , actor_from( request ).user.id )
	except HouseError as error:
		raise refusal( error ) from None
	request.app.state.changes.tell_everyone( "devices" )
	return _one( request , body.device_id )


# ---------------------------------------------------------------------------
# adding and pairing
# ---------------------------------------------------------------------------


class FoundDevice( Reply ):
	"""A device heard on the network and not added yet."""

	api_name: ClassVar[ str ] = "FoundDevice"
	id: str
	name: str
	kind: Kind
	model: str
	address: str
	pair: Annotated[ bool , Meta( description="Two speakers that play as one." ) ]
	present: Annotated[ bool , Meta( description="false when it has gone quiet since." ) ]


class FoundList( Reply ):
	found: list[ FoundDevice ]


@route(
	"GET /api/devices/found" , summary="Devices on the network that are not added" ,
	tag="Devices" , feature="devices" ,
	description="Heard so far: the server listens all the time. Another app's or a neighbor's device is not listed, only Apple TVs and HomePods." ,
	mcp="devices_found" , read_only=True , enabled=devices_on ,
)
def list_found( request: Request ) -> FoundList:
	added = house.listed( house_store( request ) , BUCKET_DEVICES )
	known = { each[ "identifier" ] for each in added } | { each[ "group_id" ] for each in added if each[ "group_id" ] }
	return FoundList( found=[
		FoundDevice( id=each.id , name=each.group_name or each.name , kind=each.kind , model=each.model , address=each.address , pair=bool( each.group_id ) , present=each.present )  # type: ignore[arg-type]
		for each in hub_of( request ).discovery.listed() if each.id not in known and each.group_id not in known
	])


class AddDevice( RequestType ):
	found_id: Annotated[ str , Meta( description="A found device's id, from GET /api/devices/found." ) ] = ""
	address: Annotated[ str , Meta( description="Or its IPv4 address, for one that is not found by itself. An Apple TV with the Tailscale app can be added by its Tailscale address (100.x.y.z) from anywhere." ) ] = ""
	name: Annotated[ str , Meta( description="Left out: what the device calls itself." ) ] = ""


@route(
	"POST /api/devices" , summary="Add a device" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) ,
	description="By found_id or by address. An Apple TV then has to be paired; a HomePod works at once if its Home lets people on the same network use it." ,
	mcp="device_add" , enabled=devices_on ,
)
def add_device( request: Request , body: AddDevice ) -> Device:
	hub , store = hub_of( request ) , house_store( request )
	found: Found | None
	try:
		if body.found_id:
			found = next( ( each for each in hub.discovery.listed() if each.id == body.found_id ) , None )
		else:
			address = models.clean_address( body.address )
			found = hub.call( lambda: driver_for( "apple_tv" ).identify( address ) , SLOW_SECONDS )
		if found is None:
			raise NotConnectedError( "no Apple TV or HomePod answers there" )
		record = models.add( store , found , body.name , not body.found_id , actor_from( request ).user.id )
		automations.add_example( store )
	except ( HouseError , DeviceError ) as error:
		raise refusal( error ) from None
	audit( request , KIND_ADMIN , "device added" , { "device_id": record[ "id" ] , "name": record[ "name" ] } )
	_resync( request )
	return _one( request , record[ "id" ] )


class RenameDevice( DevicePath ):
	name: Annotated[ str , Meta( description="1 to 60 characters." ) ]
	expect: Annotated[ str | None , Meta( description="The name you believe it has: a 409 when it is another by now." ) ] = None


@route(
	"POST /api/devices/{device_id}/rename" , summary="Rename a device" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) , description="Here, not on the device itself." ,
	mcp="device_rename" , enabled=devices_on ,
)
def rename_device( request: Request , body: RenameDevice ) -> Device:
	def mutate( record: Record ) -> None:
		if body.expect is not None and record[ "name" ] != body.expect:
			raise StaleRecordError()
		record[ "name" ] = name

	device_or_404( request , body.device_id )
	try:
		name = house.clean_name( body.name )
		house.change( house_store( request ) , BUCKET_DEVICES , body.device_id , mutate )
	except ( HouseError , StaleRecordError ) as error:
		raise refusal( error ) from None
	audit( request , KIND_ADMIN , "device renamed" , { "device_id": body.device_id , "name": name } )
	_resync( request )
	return _one( request , body.device_id )


@route(
	"POST /api/devices/{device_id}/delete" , summary="Forget a device" ,
	tag="Devices" , feature="devices" ,
	description="Its pairing goes with it. It can be put back for a few minutes." ,
	mcp="device_forget" , destructive=True , enabled=devices_on ,
)
def delete_device( request: Request , body: DevicePath ) -> OkReply:
	record = device_or_404( request , body.device_id )
	house.delete( house_store( request ) , BUCKET_DEVICES , body.device_id , actor_from( request ).user.id )
	audit( request , KIND_ADMIN , "device forgotten" , { "device_id": body.device_id , "name": record[ "name" ] } )
	_resync( request )
	return OkReply( ok=True )


@route(
	"POST /api/devices/{device_id}/restore" , summary="Put back a forgotten device" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) ,
	description="With its pairing, while the deletion can still be undone." ,
	mcp="device_restore" , enabled=devices_on ,
)
def restore_device( request: Request , body: DevicePath ) -> Device:
	store = house_store( request )
	wanted = store.get( BUCKET_DEVICES , body.device_id )
	if wanted is not None and any( each[ "identifier" ] == wanted[ "identifier" ] for each in house.listed( store , BUCKET_DEVICES ) ):
		raise refusal( models.AlreadyAddedError() )
	try:
		house.restore( store , BUCKET_DEVICES , body.device_id )
	except RestoreError as error:
		raise restore_refusal( error , NO_SUCH_DEVICE ) from None
	audit( request , KIND_ADMIN , "device restored" , { "device_id": body.device_id } )
	_resync( request )
	return _one( request , body.device_id )


class BeginPairing( DevicePath ):
	protocol: Annotated[ Protocol , Meta( description="airplay is the remote, volume and what is playing. companion is apps and typing." ) ]


@route(
	"POST /api/devices/{device_id}/pair" , summary="Show a PIN on the device" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) ,
	description="The Apple TV shows a PIN for about two minutes. Send it to .../pair/finish." ,
	mcp="device_pair_start" , enabled=devices_on ,
)
def begin_pairing( request: Request , body: BeginPairing ) -> OkReply:
	device_or_404( request , body.device_id )
	hub = hub_of( request )
	try:
		hub.call( lambda: hub.begin_pairing( body.device_id , body.protocol ) , SLOW_SECONDS )
	except DeviceError as error:
		raise refusal( error ) from None
	return OkReply( ok=True )


class FinishPairing( DevicePath ):
	pin: Annotated[ str , Meta( pattern="^[0-9]{4,8}$" , description="The digits on the screen." , extra={ "error": "the PIN is the digits on the screen" } ) ]


@route(
	"POST /api/devices/{device_id}/pair/finish" , summary="Finish pairing with the PIN" ,
	tag="Devices" , feature="devices" , errors=( 409 , ) , description="A PIN is good for one try: after a wrong one, start again." ,
	mcp="device_pair_finish" , enabled=devices_on ,
)
def finish_pairing( request: Request , body: FinishPairing ) -> Device:
	device_or_404( request , body.device_id )
	hub = hub_of( request )
	try:
		protocol , key = hub.call( lambda: hub.finish_pairing( body.device_id , body.pin ) , SLOW_SECONDS )
	except DeviceError as error:
		raise refusal( error ) from None
	models.set_credential( house_store( request ) , body.device_id , protocol , key )
	audit( request , KIND_ADMIN , "device paired" , { "device_id": body.device_id , "protocol": protocol } )
	_resync( request )
	return _one( request , body.device_id )


@route(
	"POST /api/devices/{device_id}/pair/cancel" , summary="Stop pairing" ,
	tag="Devices" , feature="devices" , description="Takes the PIN off the screen." ,
	mcp="device_pair_cancel" , enabled=devices_on ,
)
def cancel_pairing( request: Request , body: DevicePath ) -> OkReply:
	hub = hub_of( request )
	with suppress( DeviceError ):
		hub.call( lambda: hub.cancel_pairing( body.device_id ) )
	return OkReply( ok=True )


class ImportPairings( RequestType ):
	content: Annotated[ str , Meta( max_length=200_000 , description="The text of a pyatv.conf file." , extra={ "error": "that file is too big to be a pyatv.conf" } ) ]


class ImportReply( Reply ):
	added: Annotated[ list[ str ] , Meta( description="Names of devices that were added with their pairing." ) ]
	updated: Annotated[ list[ str ] , Meta( description="Names of devices that already were here and have it now." ) ]


@route(
	"POST /api/devices/import" , summary="Bring over pairings made with pyatv" ,
	tag="Devices" , access=SESSION_ONLY , feature="devices" , errors=( 409 , ) ,
	description="Reads a pyatv.conf and keeps the pairings of devices that are on the network now, or already added. The keys are stored encrypted and never answered." ,
)
def import_pairings( request: Request , body: ImportPairings ) -> ImportReply:
	hub , store = hub_of( request ) , house_store( request )
	added: list[ str ] = []
	updated: list[ str ] = []
	try:
		keys = models.parse_pyatv_conf( body.content )
		here = { each[ "identifier" ]: each for each in house.listed( store , BUCKET_DEVICES ) }
		heard = { each.id: each for each in hub.discovery.listed() }
		for identifier , credentials in keys.items():
			if identifier in here:
				for protocol , key in credentials.items():
					models.set_credential( store , here[ identifier ][ "id" ] , protocol , key )
				updated.append( here[ identifier ][ "name" ] )
			elif identifier in heard:
				added.append( models.add( store , heard[ identifier ] , "" , False , actor_from( request ).user.id , credentials )[ "name" ] )
		if not added and not updated:
			raise NotConnectedError( "none of the devices in that file are on the network right now" )
		automations.add_example( store )
	except ( HouseError , DeviceError ) as error:
		raise refusal( error ) from None
	audit( request , KIND_ADMIN , "pairings imported" , { "added": added , "updated": updated } )
	_resync( request )
	return ImportReply( added=added , updated=updated )
