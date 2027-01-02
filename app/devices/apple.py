"""Apple TVs and HomePods, through pyatv.

What the probes taught us (NOTES.md) and this file holds to:
- pyatv keeps weak references to listeners, so the connection keeps its own.
- The volume reads 0.0 after connecting until the first update: that is "not
  known yet" here, never zero.
- A single scan of an address sometimes gets no answer, so it is asked again.
- Headphones are an output device that is there only while they are connected.
"""
from __future__ import annotations

import asyncio
import json
import plistlib
import re
from collections.abc import Awaitable
from contextlib import suppress
from datetime import datetime , timezone
from typing import Any
from urllib.parse import quote , urlsplit

import pyatv
from pyatv import exceptions
from pyatv.const import DeviceState , FeatureName , FeatureState , InputAction , KeyboardFocusState , MediaType , PowerState , Protocol , RepeatState , ShuffleState
from pyatv.interface import AudioListener , BaseConfig , DeviceListener , KeyboardListener , PowerListener , PushListener
from pyatv.protocols.companion.api import MediaControlCommand
from pyatv.protocols.mrp import messages , protobuf

from app.devices import caption_track , collection , direct , discovery , enhance , noise_control , prime , scene , siri , up_next
from app.devices.driver import (
	IDLE ,
	KIND_APPLE_TV ,
	KIND_HOMEPOD ,
	PAUSED ,
	PLAYING ,
	Changed ,
	Connection ,
	DeviceError ,
	Driver ,
	Found ,
	Lost ,
	NeedsPairingError ,
	NotConnectedError ,
	NotSupportedError ,
	Pairing ,
	PairingError ,
	Target ,
)

SCAN_TRIES = 3
SCAN_SECONDS = 4
CONNECT_SECONDS = 20
CLOSE_SECONDS = 3
QUEUE_SECONDS = 8
# Both sides: with one left out, pyatv asks Apple for a height it refuses.
ARTWORK_WIDTH = 600

PROTOCOLS = { "airplay": Protocol.AirPlay , "companion": Protocol.Companion , "raop": Protocol.RAOP }

# A button: pyatv's method, the feature that says whether it works now, and
# whether it can be held down or pressed twice.
BUTTONS: dict[ str , tuple[ str , FeatureName , bool ] ] = {
	"up": ( "up" , FeatureName.Up , True ) ,
	"down": ( "down" , FeatureName.Down , True ) ,
	"left": ( "left" , FeatureName.Left , True ) ,
	"right": ( "right" , FeatureName.Right , True ) ,
	"select": ( "select" , FeatureName.Select , True ) ,
	"menu": ( "menu" , FeatureName.Menu , True ) ,
	"home": ( "home" , FeatureName.Home , True ) ,
	"top_menu": ( "top_menu" , FeatureName.TopMenu , False ) ,
	"play": ( "play" , FeatureName.Play , False ) ,
	"pause": ( "pause" , FeatureName.Pause , False ) ,
	"play_pause": ( "play_pause" , FeatureName.PlayPause , False ) ,
	"stop": ( "stop" , FeatureName.Stop , False ) ,
	"next": ( "next" , FeatureName.Next , False ) ,
	"previous": ( "previous" , FeatureName.Previous , False ) ,
	"skip_forward": ( "skip_forward" , FeatureName.SkipForward , False ) ,
	"skip_backward": ( "skip_backward" , FeatureName.SkipBackward , False ) ,
	"volume_up": ( "volume_up" , FeatureName.VolumeUp , False ) ,
	"volume_down": ( "volume_down" , FeatureName.VolumeDown , False ) ,
	# pyatv has no method for it: see _mute.
	"mute": ( "" , FeatureName.VolumeUp , False ) ,
	"channel_up": ( "channel_up" , FeatureName.ChannelUp , False ) ,
	"channel_down": ( "channel_down" , FeatureName.ChannelDown , False ) ,
	"screensaver": ( "screensaver" , FeatureName.Screensaver , False ) ,
	"guide": ( "guide" , FeatureName.Guide , False ) ,
	"control_center": ( "control_center" , FeatureName.ControlCenter , False ) ,
}
HOLDABLE = tuple( name for name , ( _method , _feature , holds ) in BUTTONS.items() if holds )
ACTIONS = { "tap": InputAction.SingleTap , "double": InputAction.DoubleTap , "hold": InputAction.Hold }

# What else a screen wants to know it can do.
ABILITIES: dict[ str , FeatureName ] = {
	"set_volume": FeatureName.SetVolume ,
	"seek": FeatureName.SetPosition ,
	"turn_on": FeatureName.TurnOn ,
	"turn_off": FeatureName.TurnOff ,
	"apps": FeatureName.AppList ,
	"launch": FeatureName.LaunchApp ,
	"type": FeatureName.TextSet ,
	"artwork": FeatureName.Artwork ,
	"speakers": FeatureName.SetOutputDevices ,
	"shuffle": FeatureName.SetShuffle ,
	# Needs the same connection as the list of apps, and no more than that.
	"captions": FeatureName.AppList ,
	"reduce_loud_sounds": FeatureName.AppList ,
	"appearance": FeatureName.AppList ,
}

# The TV's caption setting in the numbers of its Companion protocol, which pyatv
# names a command for and never sends. Off still shows the captions a film
# forces, such as for another language. 4 switches between on and off.
CAPTIONS = { "auto": 1 , "on": 2 , "off": 3 }
CAPTIONS_FIELD = "_mcs"

# Reduce Loud Sounds over Companion. The field is spelled as Apple spells it:
# without it the TV accepts the request and does nothing.
LOUD_SOUNDS , LOUD_SOUNDS_FIELD = "ToggleReduceLoudSounds" , "ReduceLoundSoundsEnabled"
# Between the two it is sent, as it was when that was seen to work.
LOUD_SOUNDS_SECONDS = 0.5

# Light or dark over Companion. Without its field the TV answers and does nothing.
APPEARANCE , APPEARANCE_FIELD = "ToggleSystemAppearance" , "SystemAppearanceLight"

# The TV fades out over the time its answer gives, then pauses by itself, which
# took up to a second more.
FADE_OUT = 0
FADE_MAX_SECONDS , FADE_PAUSE_SECONDS = 3.0 , 1.0

# The mute key of a USB keyboard: HID's consumer page, and its usage there.
MUTE_KEY = ( 0x0C , 0xE2 )
# The microphone button of Apple's remote, the same way.
SIRI_KEY = ( 0x0C , 0x04 )
SIRI_SECONDS = 4
# With Type to Siri on, a keyboard opens at about the time that it records.
SIRI_KEYBOARD_SECONDS = 0.5
# The keyboard loses what comes faster than this, and goes when it is sent.
SIRI_TYPE_SECONDS , SIRI_SENT_SECONDS = 0.4 , 3
# What the TV says over Companion when another app comes to the front: the
# first text in it is that app, and Home is one.
SHELF_EVENT = "TopShelfItems"
HOME_APP = "com.apple.HeadBoard"
# Apps of the TV itself that its list of apps leaves out.
SYSTEM_APPS = { HOME_APP: "Home" , "com.apple.TVSettings": "Settings" }

# The speeds Apple's player and Tubi offer, forward and backward. Nothing was
# seen to offer 1.5.
SCAN_SPEEDS = ( 8 , 24 , 48 , 96 )
# How many apps are swiped away before looking, and how often it looks. A
# swipe too many does nothing but bump against Home.
CLOSE_AT_ONCE , CLOSE_ROUNDS = 3 , 8
CLOSE_SECONDS = 90

# A HomePod answers to a remote's whole set, most of which means nothing on a
# speaker: these are what it is asked to do.
SPEAKER_CAN = frozenset( {
	"play" , "pause" , "play_pause" , "stop" , "next" , "previous" , "skip_forward" , "skip_backward" , "volume_up" , "volume_down" , "set_volume" , "seek" , "artwork" , "shuffle" ,
})

YOUTUBE_HOSTS = frozenset( { "youtube.com" , "www.youtube.com" , "m.youtube.com" , "music.youtube.com" } )
PEACOCK_HOSTS = frozenset( { "peacocktv.com" , "www.peacocktv.com" } )
PEACOCK_LINK = "https://www.peacocktv.com/deeplink?deeplinkData="
_UUID = r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}"
# A movie or an episode. A whole series has a number for an id, and is not one.
_PEACOCK_TITLE = re.compile( rf"/(?:watch-online|watch/asset)/(?:movies|tv)/(?:[^/]+/)+({_UUID})/?" )
HULU_HOSTS = frozenset( { "hulu.com" , "www.hulu.com" } )
# /series/the-bear-05eb6a8e-...: the name is for people, the id is what counts.
_HULU_TITLE = re.compile( rf"/(series|movie|watch)/(?:[^/]*-)?({_UUID})/?" )


def tv_link( app: str ) -> str:
	"""A YouTube, Hulu or Peacock link the way its Apple TV app takes it: not
	the web address people copy."""
	try:
		parts = urlsplit( app )
		host = ( parts.hostname or "" ).lower()
	except ValueError:
		return app
	if parts.scheme.lower() not in ( "http" , "https" ):
		return app
	if host in HULU_HOSTS:
		title = _HULU_TITLE.fullmatch( parts.path )
		return f"hulu://{title[ 1 ]}/{title[ 2 ]}" if title else app
	if host in PEACOCK_HOSTS:
		title = _PEACOCK_TITLE.fullmatch( parts.path )
		if not title:
			return app
		data = { "pvid": title[ 1 ] , "type": "PROGRAMME" , "action": "PLAY" }
		return PEACOCK_LINK + quote( json.dumps( data , separators = ( "," , ":" ) ) )
	query = f"&{parts.query}" if parts.query else ""
	if host == "youtu.be" and parts.path.strip( "/" ):
		return f"youtube://www.youtube.com/watch?v={parts.path.strip( '/' )}{query}"
	if host in YOUTUBE_HOSTS:
		kind , _ , video = parts.path.strip( "/" ).partition( "/" )
		if kind in ( "shorts" , "live" ) and video:
			return f"youtube://www.youtube.com/watch?v={video}{query}"
		return f"youtube://www.youtube.com{parts.path}" + ( f"?{parts.query}" if parts.query else "" )
	return app


VOLUME_STEPS = { "volume_up": 5 , "volume_down": -5 }

MEDIA = { MediaType.Video: "video" , MediaType.Music: "music" , MediaType.TV: "tv" }
# Loading and seeking are on the way to something else: they say nothing new.
STATES = {
	DeviceState.Playing: PLAYING ,
	DeviceState.Paused: PAUSED ,
	DeviceState.Idle: IDLE ,
	DeviceState.Stopped: IDLE ,
}


async def _ask[ T ]( work: Awaitable[ T ] ) -> T:
	"""pyatv's refusals in this app's words."""
	try:
		return await work
	except DeviceError:
		raise
	except ( exceptions.NotSupportedError , exceptions.InvalidStateError , exceptions.BlockedStateError ):
		raise NotSupportedError() from None
	except ( exceptions.ConnectionLostError , exceptions.ConnectionFailedError , OSError ):
		raise NotConnectedError() from None
	except ( exceptions.OperationTimeoutError , TimeoutError ):
		raise DeviceError( "the device did not answer in time" ) from None
	except ( exceptions.CommandError , exceptions.ProtocolError , exceptions.PlaybackError , exceptions.InvalidResponseError ) as error:
		raise DeviceError( f"the device refused: {error}" ) from None


async def find( address: str ) -> BaseConfig | None:
	if direct.is_tailscale( address ):
		return await direct.find( address )
	loop = asyncio.get_running_loop()
	for _try in range( SCAN_TRIES ):
		configs = await pyatv.scan( loop , timeout=SCAN_SECONDS , hosts=[ address ] )
		if configs:
			return configs[ 0 ]
	return None


def _credentials( config: BaseConfig , target: Target ) -> None:
	for name , key in target.credentials.items():
		if name in PROTOCOLS:
			config.set_credentials( PROTOCOLS[ name ] , key )


class _Ears( PushListener , PowerListener , AudioListener , KeyboardListener , DeviceListener ):
	"""Every pyatv listener in one, handing what it hears to the connection."""

	def __init__( self , owner: "AppleConnection" ) -> None:
		self.owner = owner

	def playstatus_update( self , updater: Any , playstatus: Any ) -> None:
		self.owner.heard_playing( playstatus )

	def playstatus_error( self , updater: Any , exception: Exception ) -> None:
		# pyatv stops sending after an error until it is asked to start again.
		updater.start( initial_delay=5 )

	def powerstate_update( self , old_state: PowerState , new_state: PowerState ) -> None:
		self.owner.heard()

	def volume_update( self , old_level: float , new_level: float ) -> None:
		self.owner.volume = round( new_level , 1 )
		self.owner.heard()

	def volume_device_update( self , output_device: Any , old_level: float , new_level: float ) -> None:
		self.owner.heard()

	def outputdevices_update( self , old_devices: list[ Any ] , new_devices: list[ Any ] ) -> None:
		self.owner.heard()

	def focusstate_update( self , old_state: KeyboardFocusState , new_state: KeyboardFocusState ) -> None:
		self.owner.heard()

	def connection_lost( self , exception: Exception ) -> None:
		self.owner.ended( str( exception ) or type( exception ).__name__ )

	def connection_closed( self ) -> None:
		self.owner.ended( "" )


def front_app( data: dict[ str , Any ] ) -> str:
	"""The app a SHELF_EVENT is about. Empty while there is none, as in the app
	switcher."""
	try:
		objects = plistlib.loads( data[ "TopShelfItemsKey" ] )[ "$objects" ]
	except ( KeyError , TypeError , ValueError , plistlib.InvalidFileException ):
		return ""
	return next( ( each for each in objects if isinstance( each , str ) and each != "$null" ) , "" )


class AppleConnection( Connection ):
	def __init__( self , atv: Any , target: Target , changed: Changed , lost: Lost ) -> None:
		self.atv = atv
		self.target = target
		self.volume: float | None = None
		self._playing: dict[ str , Any ] | None = None
		self._changed , self._lost = changed , lost
		self._sent: dict[ str , Any ] = {}
		# The captions last seen on, for turning them on again.
		self._caption: Any = None
		# The TV saying that it records, and the microphone offered to it.
		self._recording: asyncio.Queue[ bool ] | None = None
		self._siri = asyncio.Lock()
		# The app in front, known once another one comes there.
		self._front = ""
		self._fronted: asyncio.Event | None = None
		# The title that plays in Apple's player, and the people and songs in it.
		self._titled = ""
		self._scene: dict[ str , Any ] | None = None
		self._closing = asyncio.Lock()
		self._ears = _Ears( self )
		info = atv.device_info
		self.info = { "system": str( info.operating_system.name ) , "version": info.version or "" , "model": info.raw_model or "" }

	async def start( self ) -> None:
		ears , atv = self._ears , self.atv
		atv.listener = ears
		atv.power.listener = ears
		atv.audio.listener = ears
		atv.keyboard.listener = ears
		if self._has( FeatureName.PushUpdates ):
			atv.push_updater.listener = ears
			atv.push_updater.start()
		try:
			self._playing = self._read_playing( await asyncio.wait_for( atv.metadata.playing() , 5 ) )
		except Exception:  # noqa: BLE001 -- the first update says it anyway
			pass
		with suppress( DeviceError ):
			await self.watch_front()
			# The remote works without it, whatever goes wrong.
			with suppress( Exception ):
				await self._watch_scene()
		self._sent = self.state()

	# -- what it hears -----------------------------------------------------

	def heard_playing( self , playstatus: Any ) -> None:
		self._playing = self._read_playing( playstatus )
		self.heard()

	def heard( self ) -> None:
		now = self.state()
		different = { key: value for key , value in now.items() if value != self._sent.get( key ) }
		if different:
			self._sent = now
			self._changed( different )

	def ended( self , why: str ) -> None:
		self._lost( why )

	# -- what it knows -----------------------------------------------------

	def _has( self , feature: FeatureName ) -> bool:
		return self.atv.features.get_feature( feature ).state == FeatureState.Available

	def _read( self , getter: Any , otherwise: Any = None ) -> Any:
		"""One of pyatv's properties: they raise for what the device has not
		got, or has not said yet."""
		try:
			return getter()
		except Exception:  # noqa: BLE001 -- not known is an answer
			return otherwise

	def _read_playing( self , status: Any ) -> dict[ str , Any ]:
		state = STATES.get( status.device_state )
		if state is None:
			state = self._playing[ "state" ] if self._playing else IDLE
		return {
			"state": state ,
			"title": status.title or "" ,
			"artist": status.artist or "" ,
			"album": status.album or "" ,
			"series": status.series_name or "" ,
			"season": status.season_number ,
			"episode": status.episode_number ,
			"media": MEDIA.get( status.media_type , "" ) ,
			"total": status.total_time ,
			"position": status.position ,
			"position_at": datetime.now( timezone.utc ).isoformat() ,
			"artwork_id": str( self._read( lambda: self.atv.metadata.artwork_id , "" ) or "" ) ,
			"shuffle": status.shuffle in ( ShuffleState.Songs , ShuffleState.Albums ) ,
			"repeat": { RepeatState.Track: "one" , RepeatState.All: "all" }.get( status.repeat , "" ) ,
			"speed": self._speed() ,
			** collection.read( self._read( lambda: self._players().playing.metadata ) ) ,
		}

	def _speed( self ) -> int:
		"""1, or how fast it winds. A player that waits for more of the film
		says 0, and goes on at 1."""
		rate = self._read( lambda: round( self._players().playing.metadata.playbackRate ) , 1 )
		return rate if abs( rate ) > 1 else 1

	def _offers( self , command: int ) -> Any:
		"""What the app that plays says of a command, or None."""
		return self._read( lambda: next( ( each for each in self._players().playing.supported_commands if each.command == command and each.enabled ) , None ) )

	def _players( self ) -> Any:
		"""pyatv's own record of what each app plays. It has no public way to
		the queue, so this is the one place that reaches inside."""
		return self.atv.metadata.main_instance.psm

	def state( self ) -> dict[ str , Any ]:
		app = self._read( lambda: self.atv.metadata.app )
		power = self._read( lambda: self.atv.power.power_state )
		outputs = self._read( lambda: self.atv.audio.output_devices , [] ) or []
		focus = self._read( lambda: self.atv.keyboard.text_focus_state )
		can = [ name for name , ( _method , feature , _holds ) in BUTTONS.items() if self._read( lambda wanted=feature: self._has( wanted ) , False ) ]
		can += [ name for name , feature in ABILITIES.items() if self._read( lambda wanted=feature: self._has( wanted ) , False ) ]
		heard = [ { "id": each.identifier , "name": each.name or "" } for each in outputs ]
		if noise_control.headphones( heard ):
			can.append( "noise_control" )
		speaker = self.target.kind == KIND_HOMEPOD
		if "up" in can:
			can.append( "siri" )
		if "apps" in can:
			can += [ "close_apps" , "up_next" ]
		front = None if app is None or not app.identifier else { "id": app.identifier , "name": app.name or app.identifier }
		if "select" in can and enhance.possible( front , self._playing ):
			can.append( "enhance_dialogue" )
		if "apps" in can and self._playing and self._playing[ "state" ] != IDLE:
			if self._offers( protobuf.CommandInfo_pb2.EnableLanguageOption ):
				can.append( "audio_language" )
			rates = self._offers( protobuf.CommandInfo_pb2.ChangePlaybackRate )
			if rates and set( SCAN_SPEEDS ) <= { round( each ) for each in rates.supportedRates }:
				can.append( "scan" )
		if speaker:
			can = [ name for name in can if name in SPEAKER_CAN ]
		volume = self.volume
		if "set_volume" not in can:
			# What it last was with AirPods on says nothing about the TV.
			volume = None
		elif volume is None:
			# Said while connecting, before anyone listened. 0.0 is also what
			# it reads when nothing was said, so that stays unknown.
			said = self._read( lambda: self.atv.audio.volume , 0.0 )
			volume = round( said , 1 ) if said else None
		return {
			"power": None if speaker else { PowerState.On: True , PowerState.Off: False }.get( power ) ,
			"volume": volume ,
			"outputs": heard ,
			"playing": self._playing ,
			"app": front ,
			"front": self._front ,
			"scene": self._titled if self._scene else "" ,
			"typing": focus == KeyboardFocusState.Focused ,
			"can": sorted( can ) ,
		}

	# -- what it does ------------------------------------------------------

	async def press( self , button: str , action: str ) -> None:
		if button in VOLUME_STEPS and action == "tap" and self.target.kind == KIND_HOMEPOD:
			await self._step_volume( VOLUME_STEPS[ button ] )
			return
		method , _feature , holds = BUTTONS[ button ]
		if action != "tap" and not holds:
			raise NotSupportedError( "that button can only be pressed once" )
		if button == "mute":
			await self._mute()
			return
		call = getattr( self.atv.remote_control , method )
		await _ask( call( action=ACTIONS[ action ] ) if holds else call() )

	async def _mute( self ) -> None:
		"""Mutes, or brings back the volume from before. The TV answers neither
		press, so there is nothing to wait for."""
		players = None if self.target.kind == KIND_HOMEPOD else self._read( self._players )
		if players is None:
			raise NotSupportedError()
		for down in ( True , False ):
			await _ask( players.protocol.send( messages.send_hid_event( *MUTE_KEY , down ) ) )

	async def ask_siri( self , packets: list[ bytes ] , text: str = "" ) -> None:
		"""Hold the microphone button and say this, as fast as it is spoken. A TV
		with Type to Siri on opens a keyboard and does not listen: the text is
		typed there instead."""
		players = None if self.target.kind == KIND_HOMEPOD else self._read( self._players )
		if players is None:
			raise NotSupportedError()
		protocol = players.protocol
		async with self._siri:
			typing = self._typing()
			if typing and text:
				# Nothing tells it from the keyboard of Siri.
				raise DeviceError( "a keyboard is open on the TV: close it first" )
			if self._recording is None:
				heard: asyncio.Queue[ bool ] = asyncio.Queue()
				protocol.listen_to( protobuf.SET_RECORDING_STATE_MESSAGE , lambda message: heard.put_nowait( protobuf.extract_inner( message ).state == protobuf.SetRecordingStateMessage.Recording ) )
				answer = await _ask( asyncio.wait_for( protocol.send_and_receive( siri.microphone() ) , QUEUE_SECONDS ) )
				if protobuf.extract_inner( answer ).errorCode:
					raise DeviceError( "the TV did not take the microphone" )
				self._recording = heard
			recording = self._recording
			while not recording.empty():
				recording.get_nowait()
			await _ask( protocol.send( messages.send_hid_event( *SIRI_KEY , True ) ) )
			try:
				try:
					listening = await asyncio.wait_for( recording.get() , SIRI_SECONDS )
				except TimeoutError:
					listening = False
				keyboard = not typing and await self._typing_becomes( True , SIRI_KEYBOARD_SECONDS )
				if not keyboard:
					if not listening:
						raise DeviceError( "Siri did not start listening: is it on in the TV's settings?" )
					await self._say( protocol , recording , packets )
			finally:
				await _ask( protocol.send( messages.send_hid_event( *SIRI_KEY , False ) ) )
			if keyboard:
				await self._type_to_siri( text )

	async def _say( self , protocol: Any , recording: asyncio.Queue[ bool ] , packets: list[ bytes ] ) -> None:
		loop = asyncio.get_running_loop()
		began = loop.time()
		for number , packet in enumerate( packets ):
			if not recording.empty():
				# It has heard enough.
				break
			await _ask( protocol.send( siri.sound( packet , number ) ) )
			await asyncio.sleep( max( 0 , began + ( number + 1 ) * siri.FRAME_SECONDS - loop.time() ) )

	async def _type_to_siri( self , text: str ) -> None:
		await asyncio.sleep( SIRI_TYPE_SECONDS )
		if not text:
			await self.press( "menu" , "tap" )
			raise DeviceError( "Type to Siri is on in the TV's settings, so it does not listen: type it instead" )
		await self.write_text( text , "set" )
		await asyncio.sleep( SIRI_TYPE_SECONDS )
		# Done is under the letters. A Return key closes the keyboard unsent.
		await self.press( "down" , "tap" )
		await asyncio.sleep( SIRI_TYPE_SECONDS )
		await self.press( "select" , "tap" )
		if not await self._typing_becomes( False , SIRI_SENT_SECONDS ):
			raise DeviceError( "the keyboard of Siri did not close: what was typed may not be sent" )

	def _typing( self ) -> bool:
		return self._read( lambda: self.atv.keyboard.text_focus_state ) == KeyboardFocusState.Focused

	async def _typing_becomes( self , wanted: bool , seconds: float ) -> bool:
		loop = asyncio.get_running_loop()
		until = loop.time() + seconds
		while self._typing() != wanted:
			if loop.time() >= until:
				return False
			await asyncio.sleep( 0.05 )
		return True

	async def _step_volume( self , step: int ) -> None:
		"""A HomePod takes its volume buttons and does nothing with them."""
		level = self.state()[ "volume" ]
		if level is None:
			raise NotSupportedError( "its volume is not known yet" )
		level = max( 0 , min( 100 , level + step ) )
		await self.set_volume( level )
		# So a second press right away starts from here.
		self.volume = round( level , 1 )

	async def set_volume( self , level: float ) -> None:
		await _ask( self.atv.audio.set_volume( level ) )

	async def set_outputs( self , ids: list[ str ] ) -> None:
		await _ask( self.atv.audio.set_output_devices( *ids ) )

	async def set_power( self , on: bool ) -> None:
		await _ask( self.atv.power.turn_on() if on else self.atv.power.turn_off() )

	async def seek( self , position: int ) -> None:
		await _ask( self.atv.remote_control.set_position( position ) )

	async def set_shuffle( self , on: bool ) -> None:
		await _ask( self.atv.remote_control.set_shuffle( ShuffleState.Songs if on else ShuffleState.Off ) )

	async def _captions( self , command: MediaControlCommand , fields: dict[ str , int ] | None = None ) -> Any:
		api = self._read( lambda: self.atv.apps.main_instance.api )
		if api is None:
			raise NotSupportedError()
		return ( await _ask( api.mediacontrol_command( command , fields ) ) ).get( "_c" ) or {}

	async def captions( self ) -> str:
		number = ( await self._captions( MediaControlCommand.GetCaptionSettings ) ).get( CAPTIONS_FIELD )
		for setting , each in CAPTIONS.items():
			if each == number:
				return setting
		raise DeviceError( "the device did not say how its captions are set" )

	async def set_captions( self , setting: str ) -> None:
		await self._captions( MediaControlCommand.SetCaptionSettings , { CAPTIONS_FIELD: CAPTIONS[ setting ] } )
		if not await self._choose_captions( setting ):
			raise DeviceError( "the TV's captions setting is changed, but what plays now did not follow: try again in a moment, or open it again" )

	async def _choose_captions( self , setting: str ) -> bool:
		"""The same for what plays now, which does not follow the setting once
		it has started. False when it has captions and refused."""
		try:
			items = await self._queue( 1 , includeLanguageOptions=True )
		except ( DeviceError , TimeoutError ):
			# Nothing plays, or its app keeps its tracks to itself.
			return True
		if not items:
			return True
		now = caption_track.showing( items[ 0 ].currentLanguageOptions )
		self._caption = now or self._caption
		if setting == "auto":
			# Refused by a player that has started, and no loss: the setting is made.
			await self._send_caption( protobuf.CommandInfo_pb2.EnableLanguageOption , caption_track.automatic() )
			return True
		if setting == "off":
			return now is None or await self._send_caption( protobuf.CommandInfo_pb2.DisableLanguageOption , now )
		if now is not None:
			# Asking for the one that is on is refused.
			return True
		# The list can still be the one from while the film loaded, whose names
		# are refused: what was on before is then the one that works.
		wanted = caption_track.best( items[ 0 ].availableLanguageOptions , items[ 0 ].currentLanguageOptions )
		if wanted is None:
			return True
		for track in ( wanted , self._caption ):
			if track is not None and await self._send_caption( protobuf.CommandInfo_pb2.EnableLanguageOption , track ):
				return True
		return False

	async def sounds( self ) -> list[ dict[ str , Any ] ]:
		items = await self._queue( 1 , includeLanguageOptions=True )
		if not items:
			return []
		now = next( ( each for each in items[ 0 ].currentLanguageOptions if each.type == caption_track.SOUND ) , None )
		chosen = caption_track.name( now ) if now is not None else ""
		return [
			{ "id": caption_track.name( each ) , "language": each.languageTag , "name": each.displayName or each.languageTag , "on": caption_track.name( each ) == chosen }
			for each in caption_track.sounds( items[ 0 ].availableLanguageOptions )
		]

	async def set_sound( self , sound: str ) -> None:
		items = await self._queue( 1 , includeLanguageOptions=True )
		tracks = caption_track.sounds( items[ 0 ].availableLanguageOptions ) if items else []
		track = next( ( each for each in tracks if caption_track.name( each ) == sound ) , None )
		if track is None:
			raise NotSupportedError( "what plays is not in that language" )
		if any( caption_track.name( each ) == sound for each in items[ 0 ].currentLanguageOptions ):
			return
		if not await self._send_caption( protobuf.CommandInfo_pb2.EnableLanguageOption , track ):
			raise DeviceError( "the app that plays refused that language" )

	async def scan( self , speed: int ) -> None:
		if speed == 1:
			request = messages.command( protobuf.CommandInfo_pb2.Play )
		elif abs( speed ) in SCAN_SPEEDS and self._offers( protobuf.CommandInfo_pb2.ChangePlaybackRate ):
			request = messages.command( protobuf.CommandInfo_pb2.ChangePlaybackRate , playbackRate=float( speed ) )
		else:
			raise NotSupportedError( "the app that plays cannot do that" )
		await _ask( asyncio.wait_for( self._players().protocol.send_and_receive( request ) , QUEUE_SECONDS ) )

	async def _send_caption( self , command: int , track: Any ) -> bool:
		request = messages.command( command )
		protobuf.extract_inner( request ).options.languageOption = caption_track.archive( track )
		answer = await _ask( asyncio.wait_for( self._players().protocol.send_and_receive( request ) , QUEUE_SECONDS ) )
		return protobuf.extract_inner( answer ).handlerReturnStatus == protobuf.HandlerReturnStatus.Success

	async def set_reduce_loud_sounds( self , on: bool ) -> None:
		api = self._read( lambda: self.atv.apps.main_instance.api )
		if api is None:
			raise NotSupportedError()
		# The same value twice is ignored, even when the setting was changed on
		# the TV in between. So the other one goes first.
		for index , value in enumerate( ( not on , on ) ):
			if index:
				await asyncio.sleep( LOUD_SOUNDS_SECONDS )
			await _ask( asyncio.wait_for( api._send_command( LOUD_SOUNDS , { LOUD_SOUNDS_FIELD: value } ) , QUEUE_SECONDS ) )

	async def set_appearance( self , light: bool ) -> None:
		api = self._read( lambda: self.atv.apps.main_instance.api )
		if api is None:
			raise NotSupportedError()
		await _ask( asyncio.wait_for( api._send_command( APPEARANCE , { APPEARANCE_FIELD: light } ) , QUEUE_SECONDS ) )

	async def fade_out( self ) -> None:
		players = None if self.target.kind == KIND_HOMEPOD else self._read( self._players )
		if players is None:
			raise NotSupportedError()
		request = messages.create( protobuf.ProtocolMessage.AUDIO_FADE_MESSAGE )
		protobuf.extract_inner( request ).fadeType = FADE_OUT
		answer = await _ask( asyncio.wait_for( players.protocol.send_and_receive( request ) , QUEUE_SECONDS ) )
		if answer.type != protobuf.ProtocolMessage.AUDIO_FADE_RESPONSE_MESSAGE:
			raise DeviceError( "the device did not fade its sound" )
		seconds = protobuf.extract_inner( answer ).fadeDuration / 1000
		await asyncio.sleep( min( max( seconds , 0 ) , FADE_MAX_SECONDS ) + FADE_PAUSE_SECONDS )

	async def set_noise_control( self , mode: str ) -> None:
		players = self._read( self._players )
		worn = noise_control.headphones( self.state()[ "outputs" ] )
		if players is None or not worn:
			raise NotSupportedError( "no AirPods are connected to it" )
		for each in worn:
			answer = await _ask( asyncio.wait_for( players.protocol.send_and_receive( noise_control.message( mode , each ) ) , QUEUE_SECONDS ) )
			if answer.errorDescription:
				raise DeviceError( f"the device refused: {answer.errorDescription}" )

	async def apps( self ) -> list[ dict[ str , str ] ]:
		listed = await _ask( self.atv.apps.app_list() )
		return sorted( ( { "id": each.identifier , "name": each.name or each.identifier } for each in listed ) , key=lambda each: each[ "name" ].lower() )

	async def launch( self , app: str ) -> None:
		link = await asyncio.to_thread( prime.app_link , tv_link( app ) )
		await _ask( self.atv.apps.launch_app( link ) )

	async def _heard_front( self , data: dict[ str , Any ] ) -> None:
		name = front_app( data )
		if name and self._fronted is not None:
			self._front = name
			self._fronted.set()
			self.heard()

	async def watch_front( self ) -> None:
		api = self._read( lambda: self.atv.apps.main_instance.api )
		if api is None or self.target.kind == KIND_HOMEPOD:
			raise NotSupportedError()
		if self._fronted is None:
			self._fronted = asyncio.Event()
			api.listen_to( SHELF_EVENT , self._heard_front )
			# It mostly comes unasked, but not always to a new connection.
			with suppress( Exception ):
				await asyncio.wait_for( api.subscribe_event( SHELF_EVENT ) , QUEUE_SECONDS )

	async def _watch_scene( self ) -> None:
		api = self.atv.apps.main_instance.api
		api.listen_to( scene.EVENT , self._heard_scene )
		await _ask( asyncio.wait_for( api.subscribe_event( scene.EVENT ) , QUEUE_SECONDS ) )

	async def _heard_scene( self , data: dict[ str , Any ] ) -> None:
		raw = data.get( scene.FIELD )
		info = up_next.unpack( raw ) if isinstance( raw , bytes ) else {}
		title = scene.title_of( info )
		if title is None:
			return
		# It comes again with every pause, most of it a picture.
		if title == self._titled and self._scene is not None:
			return
		before = self._titled if self._scene else ""
		self._titled , self._scene = title , scene.read( info )
		if before != ( title if self._scene else "" ):
			self.heard()

	def scene( self ) -> dict[ str , Any ] | None:
		return self._scene

	def front( self ) -> str:
		return self._front

	def has_player( self , app: str ) -> bool:
		return app in self._read( lambda: self._players()._clients , {} )

	async def close_all( self ) -> None:
		"""Closes every app. The TV does not say how many are open, but it names
		the one that comes to the front. So a few are swiped away, and OK on the
		card that is left opens an app, or Home when there is no other."""
		await self.watch_front()
		if self._closing.locked():
			raise DeviceError( "its apps are being closed already" )
		async with self._closing:
			self._front = HOME_APP
			await self.press( "home" , "tap" )
			await asyncio.sleep( 1.5 )
			for _ in range( CLOSE_ROUNDS ):
				at_home = self._front == HOME_APP
				await self.press( "home" , "double" )
				await asyncio.sleep( 2 )
				if at_home:
					# From Home, its own card is the one picked.
					await self.press( "left" , "tap" )
					await asyncio.sleep( 1 )
				for _ in range( CLOSE_AT_ONCE ):
					await _ask( self.atv.touch.swipe( 500 , 900 , 500 , 100 , 150 ) )
					await asyncio.sleep( 0.6 )
				self._fronted.clear()
				await self.press( "select" , "tap" )
				# It says nothing when Home was in front before, too.
				with suppress( TimeoutError ):
					await asyncio.wait_for( self._fronted.wait() , 2.5 )
				if self._front == HOME_APP:
					return
				await asyncio.sleep( 0.8 )
			raise DeviceError( "some apps are still open" )

	async def close_front( self ) -> None:
		"""As a person does it: the app switcher, 1 left, and a swipe up. The
		waits are for its animations, and a shorter one loses the next step."""
		await self.press( "home" , "tap" )
		await asyncio.sleep( 1.5 )
		await self.press( "home" , "double" )
		await asyncio.sleep( 2.5 )
		await self.press( "left" , "tap" )
		await asyncio.sleep( 2 )
		await _ask( self.atv.touch.swipe( 500 , 900 , 500 , 100 , 250 ) )
		await asyncio.sleep( 1.5 )
		await self.press( "home" , "tap" )
		await asyncio.sleep( 1.5 )

	async def text( self ) -> str:
		return await _ask( self.atv.keyboard.text_get() ) or ""

	async def write_text( self , text: str , mode: str ) -> None:
		keyboard = self.atv.keyboard
		if mode == "clear":
			await _ask( keyboard.text_clear() )
		elif mode == "append":
			await _ask( keyboard.text_append( text ) )
		else:
			await _ask( keyboard.text_set( text ) )

	async def artwork( self ) -> tuple[ bytes , str ] | None:
		found = await _ask( self.atv.metadata.artwork( width=ARTWORK_WIDTH , height=ARTWORK_WIDTH ) )
		return None if found is None or not found.bytes else ( found.bytes , found.mimetype )

	async def up_next( self , after: str ) -> tuple[ list[ dict[ str , Any ] ] , str ]:
		api = self._read( lambda: self.atv.apps.main_instance.api )
		if api is None:
			raise NotSupportedError()
		answer = await _ask( asyncio.wait_for( api._send_command( up_next.REQUEST , { up_next.AFTER: after } if after else {} ) , QUEUE_SECONDS ) )
		content = answer.get( "_c" ) or {}
		raw = content.get( up_next.ITEMS ) or []
		more = content.get( up_next.AFTER )
		rows = [ each for each in ( up_next.read( one ) for one in raw if isinstance( one , bytes ) ) if each is not None ]
		return rows , more if raw and isinstance( more , str ) and more != after and up_next.TOKEN.fullmatch( more ) else ""

	async def queue( self , count: int ) -> list[ dict[ str , str ] ]:
		items = await self._queue( count + 1 )
		rows = [ { "title": each.metadata.title , "artist": each.metadata.trackArtistName , "album": each.metadata.albumName } for each in items[ 1:count + 1 ] ]
		return [ each for each in rows if each[ "title" ] ]

	async def _queue( self , length: int , **wanted: bool ) -> list[ Any ]:
		"""What plays now and what follows, as the TV describes them."""
		players = self._read( self._players )
		if players is None:
			raise NotSupportedError()
		request = messages.create( protobuf.PLAYBACK_QUEUE_REQUEST_MESSAGE )
		asked = protobuf.extract_inner( request )
		# 0 is what plays now.
		asked.location , asked.length , asked.includeMetadata = 0 , length , True
		for name , value in wanted.items():
			setattr( asked , name , value )
		answer = await _ask( asyncio.wait_for( players.protocol.send_and_receive( request ) , QUEUE_SECONDS ) )
		try:
			return list( protobuf.extract_inner( answer ).playbackQueue.contentItems )
		except Exception:  # noqa: BLE001 -- an app with no queue answers something else
			return []

	async def close( self ) -> None:
		tasks = self.atv.close()
		if tasks:
			await asyncio.wait( tasks , timeout=CLOSE_SECONDS )


class ApplePairing( Pairing ):
	def __init__( self , handler: Any ) -> None:
		self.handler = handler

	async def finish( self , pin: str ) -> str:
		self.handler.pin( pin )
		try:
			await self.handler.finish()
		except Exception as error:  # noqa: BLE001 -- pyatv raises many kinds for a wrong PIN
			print( f"[devices] pairing failed: {type(error).__name__}" , flush=True )
			raise PairingError( "the device did not accept that PIN -- start again for a new one" ) from None
		key = self.handler.service.credentials
		if not self.handler.has_paired or not key:
			raise PairingError( "the device did not accept that PIN -- start again for a new one" )
		return str( key )

	async def close( self ) -> None:
		await self.handler.close()


class AppleDriver( Driver ):
	kinds = ( KIND_APPLE_TV , KIND_HOMEPOD )

	def protocols( self , kind: str ) -> tuple[ str , ... ]:
		return ( "airplay" , "companion" ) if kind == KIND_APPLE_TV else ()

	async def connect( self , target: Target , changed: Changed , lost: Lost ) -> Connection:
		if target.kind == KIND_APPLE_TV and not target.credentials.get( "airplay" ):
			raise NeedsPairingError()
		config = await find( target.address )
		if config is None:
			raise NotConnectedError( "the device does not answer at its address" )
		if target.identifier and target.identifier.upper() not in { each.upper() for each in config.all_identifiers if each }:
			# The router gave its address to something else since.
			raise NotConnectedError( "another device has its address now" )
		_credentials( config , target )
		try:
			atv = await asyncio.wait_for( pyatv.connect( config , asyncio.get_running_loop() ) , CONNECT_SECONDS )
		except ( exceptions.AuthenticationError , exceptions.InvalidCredentialsError , exceptions.NoCredentialsError ):
			raise NeedsPairingError( "the device no longer accepts its pairing" if target.credentials else "the device has to be paired first" ) from None
		except ( exceptions.NoServiceError , exceptions.ConnectionFailedError , exceptions.ProtocolError , exceptions.OperationTimeoutError , OSError , TimeoutError ) as error:
			raise NotConnectedError( f"could not connect ({type(error).__name__})" ) from None
		connection = AppleConnection( atv , target , changed , lost )
		await connection.start()
		return connection

	async def pair( self , target: Target , protocol: str ) -> Pairing:
		config = await find( target.address )
		if config is None:
			raise NotConnectedError( "the device does not answer at its address" )
		_credentials( config , target )
		try:
			handler = await pyatv.pair( config , PROTOCOLS[ protocol ] , asyncio.get_running_loop() )
		except exceptions.NoServiceError:
			raise NotSupportedError( "the device does not offer that kind of pairing" ) from None
		try:
			await handler.begin()
		except Exception as error:  # noqa: BLE001 -- pyatv raises many kinds here
			await handler.close()
			print( f"[devices] pairing could not start: {type(error).__name__}" , flush=True )
			if isinstance( error , exceptions.BackOffError ):
				raise PairingError( "the device wants a pause after too many tries -- wait a few minutes" ) from None
			raise PairingError( "the device would not start pairing -- is it awake, and does its AirPlay setting allow this network?" ) from None
		if not handler.device_provides_pin:
			await handler.close()
			raise NotSupportedError( "the device wants a PIN typed on it, which this app does not do" )
		return ApplePairing( handler )

	async def identify( self , address: str ) -> Found | None:
		if direct.is_tailscale( address ):
			described = await direct.describe( address )
			return None if described is None else discovery.read( described[ 0 ] , address , dict( described[ 1 ] ) )
		config = await find( address )
		service = config.get_service( Protocol.AirPlay ) if config is not None else None
		if config is None or service is None:
			return None
		return discovery.read( config.name , str( config.address ) , dict( service.properties ) )
