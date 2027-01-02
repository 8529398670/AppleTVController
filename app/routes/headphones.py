"""The headphones of the house: connecting them to an Apple TV, and what may
happen by itself. The rules are in app/devices/headphones.py.

Anyone signed in may use and change them. A viewer only reads."""
from __future__ import annotations

from typing import Annotated , ClassVar

from msgspec import Meta , structs
from starlette.requests import Request

from app.apidocs import PATH , Reply , route
from app.apidocs import Request as RequestType
from app.core.db import BUCKET_HEADPHONES , Record
from app.core.security import actor_from
from app.devices.driver import DeviceError
from app.devices.hub import OWN_SPEAKERS , SLOW_SECONDS
from app.models import RestoreError , house , to_iso
from app.models import headphones as models
from app.models.house import HouseError , StaleRecordError
from app.routes.admin import OkReply
from app.routes.devices import NEEDS , _resync , house_store , hub_of , refusal
from app.routes.helpers import DateTime , Refused , restore_refusal
from app.routes.mcp_tools import devices_on


class HeadphonesRow( Reply ):
	"""A pair of headphones, where they are, and what may happen by itself."""

	api_name: ClassVar[ str ] = "Headphones"
	id: str
	name: str
	address: Annotated[ str , Meta( description="Their Bluetooth address." ) ]
	connected_to: Annotated[ str , Meta( description="The id of the Apple TV here they are connected to now, or empty. Another device, like an iPad, cannot be seen." ) ]
	enabled: Annotated[ bool , Meta( description="Whether the app may connect them without a press: the settings below, and steps of scenes, schedules and automations." ) ]
	device_id: Annotated[ str , Meta( description="The Apple TV they belong to, or empty." ) ]
	on_power: Annotated[ bool , Meta( description="Connect them when that TV turns on." ) ]
	on_play: Annotated[ bool , Meta( description="Connect them when something starts playing on it." ) ]
	bring_back: Annotated[ bool , Meta( description="Connect them again when they leave it for another device." ) ]
	automations: Annotated[ bool , Meta( description="Whether their coming and going sets off automations." ) ]
	limit: Annotated[ int , Meta( description="After this many connections in 5 minutes nothing happens by itself for 10 minutes: no connecting, and no automations." ) ]
	held_until: Annotated[ DateTime | None , Meta( description="When that is over, while it lasts." ) ]
	version: int


def _row( request: Request , record: Record ) -> HeadphonesRow:
	rules = hub_of( request ).headphones
	link , held = rules.where( record[ "address" ] ) , rules.held_until( record[ "address" ] )
	return HeadphonesRow(
		id=record[ "id" ] , name=record[ "name" ] , address=record[ "address" ] , connected_to=link.id if link is not None else "" ,
		held_until=to_iso( held ) if held is not None else None , version=record[ "version" ] , ** { key: record[ key ] for key in models.SETTINGS } ,
	)


class HeadphonesList( Reply ):
	headphones: list[ HeadphonesRow ]


@route(
	"GET /api/headphones" , summary="The headphones" ,
	tag="Headphones" , feature="devices" , description="Every pair an Apple TV here was heard with, and the ones added by address. The devices topic of GET /api/changes says when to ask again." ,
	mcp="headphones_list" , read_only=True , enabled=devices_on ,
)
def list_headphones( request: Request ) -> HeadphonesList:
	return HeadphonesList( headphones=[ _row( request , each ) for each in house.listed( house_store( request ) , BUCKET_HEADPHONES ) ] )


class AddHeadphones( RequestType ):
	address: Annotated[ str , Meta( max_length=40 , description="Their Bluetooth address, like 34:0E:22:00:00:01. An iPhone shows it under Settings, Bluetooth, the (i) beside them." ) ]
	name: Annotated[ str , Meta( description="1 to 60 characters. The name a TV gives them replaces it." ) ]


@route(
	"POST /api/headphones" , summary="Add headphones by address" ,
	tag="Headphones" , feature="devices" , description="Only needed for a pair no TV here has been heard with: the others are added by themselves. The TV's account has to know them." ,
	mcp="headphones_add" , enabled=devices_on ,
)
def add_headphones( request: Request , body: AddHeadphones ) -> HeadphonesRow:
	try:
		record = models.add( house_store( request ) , body.address , body.name , actor_from( request ).user.id )
	except HouseError as error:
		raise refusal( error ) from None
	return _told( request , record )


def _told( request: Request , record: Record ) -> HeadphonesRow:
	_resync( request )
	request.app.state.changes.tell_everyone( "devices" )
	return _row( request , record )


class HeadphonesPath( RequestType ):
	headphones_id: Annotated[ str , PATH , Meta( description="Their id, from GET /api/headphones (headphones_list over MCP)." ) ]


def _record_or_404( request: Request , headphones_id: str ) -> Record:
	record = house.get( house_store( request ) , BUCKET_HEADPHONES , headphones_id )
	if record is None:
		raise Refused( 404 , "no such headphones" )
	return record


class UpdateHeadphones( HeadphonesPath ):
	enabled: Annotated[ bool , Meta( description="Whether the app may connect them without a press." ) ]
	device_id: Annotated[ str , Meta( description="The Apple TV they belong to. The next three need one." ) ] = ""
	on_power: Annotated[ bool , Meta( description="Connect them when that TV turns on." ) ] = False
	on_play: Annotated[ bool , Meta( description="Connect them when something starts playing on it." ) ] = False
	bring_back: Annotated[ bool , Meta( description="Connect them again when they leave it for another device." ) ] = False
	automations: Annotated[ bool , Meta( description="Whether their coming and going sets off automations." ) ] = True
	limit: Annotated[ int , Meta( ge=1 , le=models.LIMIT_MAX , description="1 to 10 connections in 5 minutes, then nothing by itself for 10 minutes." , extra={ "error": "limit must be 1 to 10" } ) ] = 3
	version: Annotated[ int | None , Meta( description="The version you were looking at: a 409 when somebody changed it since. Left out, the edit goes through." ) ] = None


@route(
	"POST /api/headphones/{headphones_id}" , summary="Change what headphones do by themselves" ,
	tag="Headphones" , feature="devices" , errors=( 409 , ) , description="Every setting is replaced by what you send." ,
	mcp="headphones_update" , enabled=devices_on ,
)
def update_headphones( request: Request , body: UpdateHeadphones ) -> HeadphonesRow:
	_record_or_404( request , body.headphones_id )
	try:
		record = models.update( house_store( request ) , body.headphones_id , structs.asdict( body ) , body.version )
	except ( HouseError , StaleRecordError ) as error:
		raise refusal( error ) from None
	if record is None:
		raise Refused( 404 , "no such headphones" )
	return _told( request , record )


class ConnectHeadphones( HeadphonesPath ):
	device_id: Annotated[ str , Meta( description="The Apple TV. Left out: the one they belong to." ) ] = ""


@route(
	"POST /api/headphones/{headphones_id}/connect" , summary="Connect headphones to an Apple TV" ,
	tag="Headphones" , feature="devices" , errors=( 409 , ) ,
	description="Takes them from whatever they are connected to, an iPad or iPhone too, and wakes the TV if it sleeps. They have to be out of their case and near it. " + NEEDS ,
	mcp="headphones_connect" , enabled=devices_on ,
)
def connect_headphones( request: Request , body: ConnectHeadphones ) -> HeadphonesRow:
	record = _record_or_404( request , body.headphones_id )
	device_id = body.device_id or record[ "device_id" ]
	if not device_id:
		raise Refused( 400 , "say which TV: they belong to none" )
	hub = hub_of( request )
	try:
		hub.call( lambda: hub.link( device_id ).wear( record[ "address" ] ) , SLOW_SECONDS )
	except DeviceError as error:
		raise refusal( error ) from None
	return _row( request , record )


@route(
	"POST /api/headphones/{headphones_id}/disconnect" , summary="Disconnect headphones from their Apple TV" ,
	tag="Headphones" , feature="devices" , errors=( 409 , ) ,
	description="The TV goes back to its own sound. They are not brought back until they are connected again, or that TV turns on." ,
	mcp="headphones_disconnect" , enabled=devices_on ,
)
def disconnect_headphones( request: Request , body: HeadphonesPath ) -> HeadphonesRow:
	record = _record_or_404( request , body.headphones_id )
	hub = hub_of( request )
	link = hub.headphones.where( record[ "address" ] )
	if link is None:
		raise Refused( 409 , "they are not connected to a TV here" )
	try:
		hub.call( lambda: link.set_speakers( [ OWN_SPEAKERS ] ) )
	except DeviceError as error:
		raise refusal( error ) from None
	return _row( request , record )


@route(
	"POST /api/headphones/{headphones_id}/delete" , summary="Forget headphones" ,
	tag="Headphones" , feature="devices" , description="They are added again the next time a TV here is heard with them. They can be put back for a few minutes." ,
	mcp="headphones_forget" , destructive=True , enabled=devices_on ,
)
def delete_headphones( request: Request , body: HeadphonesPath ) -> OkReply:
	_record_or_404( request , body.headphones_id )
	house.delete( house_store( request ) , BUCKET_HEADPHONES , body.headphones_id , actor_from( request ).user.id )
	_resync( request )
	request.app.state.changes.tell_everyone( "devices" )
	return OkReply( ok=True )


@route(
	"POST /api/headphones/{headphones_id}/restore" , summary="Put back forgotten headphones" ,
	tag="Headphones" , feature="devices" , errors=( 409 , ) , description="Ones forgotten in the last few minutes, with their settings." ,
	mcp="headphones_restore" , enabled=devices_on ,
)
def restore_headphones( request: Request , body: HeadphonesPath ) -> HeadphonesRow:
	try:
		return _told( request , models.restore( house_store( request ) , body.headphones_id ) )
	except RestoreError as error:
		raise restore_refusal( error ) from None
	except HouseError as error:
		raise refusal( error ) from None
