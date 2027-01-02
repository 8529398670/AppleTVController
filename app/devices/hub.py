"""One live connection per device, and what it reports turned into events.

Each device added has a Link with a task of its own: connect, stay connected,
and on losing it try again after 2 seconds, then 4, up to a minute. Hearing
the device announce itself cuts the wait short, and its address is taken from
that announcement, so one the router moved is followed.

Everything here runs on the event loop. A route, in its worker thread, uses
call(); what an event writes to the database goes through later(), which does
the writes one after another in a worker thread, in the order they happened.

The first state after connecting is where a device already was, not something
it just did, so it makes no events: a server restarted in the middle of a film
must not act as if the film had just begun.
"""
from __future__ import annotations

import asyncio
import queue
import time
from collections.abc import Coroutine
from contextlib import suppress
from dataclasses import dataclass , field
from datetime import datetime
from typing import Any , Callable
from urllib.parse import urlsplit

from app.core import changes , config_live , instances , logs , webhooks
from app.core.db import BUCKET_DEVICES , Record , Store
from app.core.graceful import run_abandonable
from app.devices import disney , enhance , recorder , rules , spotify , tcm , twitch
from app.devices.apple import AppleDriver
from app.devices.discovery import Discovery
from app.devices.driver import (
	KIND_HOMEPOD ,
	IDLE ,
	PAUSED ,
	PLAYING ,
	Connection ,
	DeviceError ,
	Driver ,
	Found ,
	NeedsPairingError ,
	NotConnectedError ,
	NotSupportedError ,
	Pairing ,
	PairingError ,
	Target ,
	blank_state ,
)
from app.devices.headphones import CONNECT_SECONDS , KIND_HEADPHONES , Headphones
from app.models import automations , devices , house , utc_now
from app.models import headphones as models
from app.models import webhooks as webhook_models

DRIVERS: tuple[ Driver , ... ] = ( AppleDriver() , )

CALL_SECONDS = 15
# A pairing begins with a scan and a conversation; finding an address too.
SLOW_SECONDS = 40
BACKOFF = ( 2 , 4 , 8 , 15 , 30 , 60 )
# How long a changed play state has to last: an app goes through a pause or
# two on its way from one film to the next.
SETTLE_SECONDS = 2.0
# What a device says in its first moments connected is where it already was.
QUIET_SECONDS = 4.0
# Gone for longer than this and it counts as lost rather than reconnecting.
LOST_SECONDS = 120
# How long after an automation did something its echo is not an event.
ECHO_SECONDS = 8.0
# An Apple TV shows its PIN for a couple of minutes.
PAIRING_SECONDS = 150
FADE_TICK_SECONDS = 0.25
# A device's own speakers, in the list of what it can play through.
OWN_SPEAKERS = "self"
# Every HomePod on the network, where a list of speakers is asked for.
ALL_HOMEPODS = "homepods"
# The same, and every other Apple TV.
EVERYWHERE = "everywhere"
# How long a link asked to be shuffled has to start playing: the TV may want
# an OK first.
SHUFFLE_SECONDS = 90
# Music opens a link's page and waits there. After this long without playing it
# is sent the OK that presses the page's own Play. The remote's play button
# would start a station instead.
START_SECONDS = 6.0
MUSIC_APP = "com.apple.TVMusic"
MUSIC_HOSTS = ( "music.apple.com" , "geo.music.apple.com" , "itunes.apple.com" )
MUSIC_PAGES = frozenset( ( "album" , "playlist" , "song" ) )
# A TV that was just switched on is given this long to take a link.
WAKE_SECONDS = 10.0
# Several changes arriving together are one nudge to the open pages.
TELL_SECONDS = 0.15
TOPIC = "devices"

CONNECTED = "connected"
CONNECTING = "connecting"
OFFLINE = "offline"
UNPAIRED = "unpaired"

STATE_EVENTS = { PLAYING: automations.STARTED , PAUSED: automations.PAUSED , IDLE: automations.STOPPED }
WEBHOOK_EVENTS = {
	automations.HEADPHONES_ON: webhook_models.EVENT_HEADPHONES_CONNECTED ,
	automations.HEADPHONES_OFF: webhook_models.EVENT_HEADPHONES_DISCONNECTED ,
	automations.STARTED: webhook_models.EVENT_PLAYBACK_STARTED ,
	automations.STOPPED: webhook_models.EVENT_PLAYBACK_STOPPED ,
}


@dataclass
class Event:
	kind: str
	device_id: str
	device_name: str
	app: str
	at: datetime
	detail: dict[ str , Any ] = field( default_factory=dict )


def driver_for( kind: str ) -> Driver:
	return next( driver for driver in DRIVERS if kind in driver.kinds )


def opens_music( app: str ) -> bool:
	"""An Apple Music page with a Play of its own: not an artist's, or an app."""
	try:
		parts = urlsplit( app )
		host = ( parts.hostname or "" ).lower()
	except ValueError:
		return False
	return host in MUSIC_HOSTS and not MUSIC_PAGES.isdisjoint( parts.path.split( "/" ) )


def walk_seconds( app: str ) -> float:
	"""How long a link takes that is opened with the remote's buttons, and 0
	for everything a TV opens itself."""
	if twitch.channel( app ):
		return twitch.WATCH_SECONDS
	if tcm.film_id( app ):
		return tcm.WATCH_SECONDS
	return spotify.WATCH_SECONDS if spotify.item( app ) else 0


class Link:
	"""One device: its record as last read, its connection while there is one,
	and the state it was last in."""

	# Being walked through an app's menus, which a second link would derail.
	_walking = False
	# Goes up whenever somebody presses or opens something, and when that was.
	_touched = 0
	_touched_at = float( "-inf" )
	# Enhance Dialogue is being set, which takes the remote's buttons too.
	_enhancing = False

	def __init__( self , hub: "Hub" , record: Record , credentials: dict[ str , str ] ) -> None:
		self.hub = hub
		self.record = record
		self.credentials = credentials
		self.status = CONNECTING
		self.error = ""
		self.state = blank_state()
		self.info: dict[ str , str ] = {}
		self.connection: Connection | None = None
		self.recorder = recorder.Recorder( hub , self )
		self._wake = asyncio.Event()
		self._over: asyncio.Event | None = None
		self._fade = 0
		self._renewed = False
		self._settled = IDLE
		self._settling: asyncio.TimerHandle | None = None
		self._expected: dict[ str , float ] = {}
		self._quiet_until = 0.0
		self._gone_since: float | None = None
		self._reported_lost = False
		self.task = asyncio.get_running_loop().create_task( self._run() )

	@property
	def id( self ) -> str:
		return self.record[ "id" ]

	@property
	def name( self ) -> str:
		return self.record[ "name" ]

	def wake( self ) -> None:
		"""Try now rather than when the wait is over."""
		self._wake.set()

	def renew( self , record: Record , credentials: dict[ str , str ] ) -> None:
		"""The record was edited. New keys or a new address mean a new
		connection; a new name does not."""
		again = credentials != self.credentials or record[ "address" ] != self.record[ "address" ]
		self.record , self.credentials = record , credentials
		if again:
			if self._over is not None:
				self._renewed = self.connection is not None
				self._over.set()
			self.wake()

	def address( self ) -> str:
		if not self.record[ "manual" ]:
			found = self.hub.discovery.current( self.record[ "identifier" ] , self.record[ "group_id" ] )
			if found is not None:
				return found.address
		return self.record[ "address" ]

	def identifier( self ) -> str:
		"""Whose address that is: in a pair, the half that leads it now."""
		found = self.hub.discovery.current( self.record[ "identifier" ] , self.record[ "group_id" ] )
		return found.id if found is not None else self.record[ "identifier" ]

	# -- volume and speakers -----------------------------------------------

	def stop_fade( self ) -> None:
		"""Whoever touches the volume has the last word."""
		self._fade += 1

	async def set_volume( self , level: float , fade: float = 0 ) -> None:
		"""Straight to a level, or there over fade seconds."""
		self.stop_fade()
		mine , start = self._fade , self.state[ "volume" ]
		if fade > 0 and start is not None and start != level:
			began = time.monotonic()
			while ( part := ( time.monotonic() - began ) / fade ) < 1:
				await self.hub.connection( self.id ).set_volume( round( start + ( level - start ) * part , 1 ) )
				await asyncio.sleep( FADE_TICK_SECONDS )
				if mine != self._fade:
					return
		await self.hub.connection( self.id ).set_volume( level )

	def speakers( self ) -> list[ dict[ str , Any ] ]:
		"""What it can play through: itself, every HomePod on the network, a
		stereo pair being one, and the other Apple TVs, which then show what
		plays."""
		heard = self.hub.discovery
		mine = heard.found.get( self.record[ "identifier" ] )
		ids = { each[ "id" ].upper() for each in self.state[ "outputs" ] }
		together = mine.playing_with if mine is not None else ""
		# Headphones come first. They play alone, without the TV's own sound.
		rows: list[ dict[ str , Any ] ] = [
			{ "id": address , "name": each[ "name" ] , "kind": KIND_HEADPHONES , "on": address in ids , "outputs": [ address ] }
			for address , each in self.hub.headphones.known.items()
		]
		alone = any( each[ "on" ] for each in rows )
		for each in heard.listed():
			if not each.present or each.id == self.record[ "identifier" ]:
				continue
			halves = [ one for one in heard.found.values() if one.group_id == each.group_id ] if each.group_id else [ each ]
			rows.append( {
				"id": each.group_id or each.id , "name": each.group_name or each.name , "kind": each.kind ,
				# The TV does not list them all; what they announce does.
				"on": any( one.output_id in ids or ( together != "" and one.playing_with == together ) for one in halves ) ,
				"outputs": [ one.output_id for one in halves if one.output_id ] ,
			})
		own = mine.output_id if mine is not None else ""
		return [ { "id": OWN_SPEAKERS , "name": self.name , "kind": self.record[ "kind" ] , "on": not alone and ( own in ids or not any( each[ "on" ] for each in rows ) ) , "outputs": [ own ] if own else [] } , *rows ]

	def worn( self ) -> list[ str ]:
		"""The Bluetooth addresses of the headphones it plays through."""
		return [ each[ "id" ].upper() for each in self.headphones() if models.ADDRESS.fullmatch( each[ "id" ].upper() ) ]

	async def set_speakers( self , wanted: list[ str ] , by_hand: bool = True ) -> None:
		"""by_hand is a person choosing. Otherwise the headphones' own settings
		have a say."""
		rows = { each[ "id" ]: each for each in self.speakers() }
		address = next( ( each.upper() for each in wanted if ( rows[ each ][ "kind" ] == KIND_HEADPHONES if each in rows else models.ADDRESS.fullmatch( each.upper() ) ) ) , "" )
		if address and len( wanted ) > 1:
			raise NotSupportedError( "headphones play alone: choose nothing else with them" )
		if address and not by_hand:
			self.hub.headphones.check( address )
		if by_hand:
			self.hub.headphones.chosen( self , address , [ each for each in self.worn() if each != address ] )
		if address:
			await self._wear( address )
			return
		if ALL_HOMEPODS in wanted or EVERYWHERE in wanted:
			wanted = [ key for key , each in rows.items() if each[ "outputs" ] and each[ "kind" ] != KIND_HEADPHONES and ( EVERYWHERE in wanted or each[ "kind" ] == KIND_HOMEPOD ) ]
			if not wanted:
				raise NotSupportedError( "no HomePod is on the network right now" )
		if not wanted or any( each not in rows or not rows[ each ][ "outputs" ] for each in wanted ):
			raise NotSupportedError( "one of those speakers is not on the network right now" )
		await self.hub.connection( self.id ).set_outputs( [ one for each in wanted for one in rows[ each ][ "outputs" ] ] )

	async def _wear( self , address: str ) -> None:
		"""The TV takes any address and says yes to all of them: whether they
		came is heard a moment later."""
		if address in self.worn():
			return
		await self.hub.connection( self.id ).set_outputs( [ address ] )
		until = time.monotonic() + CONNECT_SECONDS
		while address not in self.worn():
			if time.monotonic() > until:
				raise DeviceError( "the headphones did not connect: they have to be out of their case, near the TV, and known to its account" )
			await asyncio.sleep( 0.1 )

	async def wear( self , address: str ) -> None:
		"""Connect these headphones, on a TV that may be asleep."""
		await self._wake_up()
		await self.set_speakers( [ address ] )

	async def launch( self , app: str , speakers: list[ str ] , shuffle: bool = False ) -> None:
		"""Open an app or a link, with its sound on those speakers from the
		start. None given leaves the sound where it is."""
		if self._walking:
			raise NotSupportedError( "it is still opening another link" )
		self.touched()
		before = self._playing_from()
		channel , item , film = twitch.channel( app ) , spotify.item( app ) , tcm.film_id( app )
		if channel or item or film:
			self._walking = True
			try:
				await self._wake_up()
				if speakers:
					await self.set_speakers( speakers )
				if item:
					await spotify.watch( self , *item )
				elif film:
					await tcm.watch( self , film )
				else:
					await twitch.watch( self , channel )
			finally:
				self._walking = False
			if shuffle and item:
				self.hub.spawn( self._shuffle_when_started( before ) )
			return
		if speakers:
			await self._wake_up()
			await self.set_speakers( speakers )
		await self.open( app )
		if opens_music( app ):
			self.hub.spawn( self._start_opened( before ) )
		if shuffle:
			self.hub.spawn( self._shuffle_when_started( before ) )

	def touched( self ) -> None:
		"""A button was pressed, or something opened: nothing that was waiting
		to press one by itself may do so any more."""
		self._touched += 1
		self._touched_at = time.monotonic()

	async def enhance_dialogue( self , level: str ) -> None:
		if self._walking or self._enhancing:
			raise DeviceError( "buttons are already being pressed on it for something else" )
		connection = self.hub.connection( self.id )
		if not self._can_enhance():
			raise NotSupportedError( "Enhance Dialogue can be set while a film plays in Apple's TV app, Tubi or Prime Video" )
		app = self.state[ "app" ][ "id" ]
		rest = self._touched_at + enhance.HIDDEN_SECONDS - time.monotonic()
		self.touched()
		mine = self._touched
		self._enhancing = True
		try:
			if rest > 0:
				await asyncio.sleep( rest )
			await enhance.choose( connection , app , level , lambda: mine == self._touched and self.connection is connection and self._can_enhance() and self.state[ "app" ][ "id" ] == app )
		finally:
			self._enhancing = False
			self._touched_at = time.monotonic()

	def _can_enhance( self ) -> bool:
		return enhance.possible( self.state[ "app" ] , self.state[ "playing" ] )

	async def open( self , app: str ) -> None:
		"""As it is, past the question Disney+ asks when this device says how."""
		self.touched()
		mine = self._touched
		connection = self.hub.connection( self.id )
		profile = self.record.get( "disney_profile" ) or 0
		presses = disney.tries( app ) if profile else 0
		if presses:
			try:
				await connection.watch_front()
			except DeviceError:
				presses = 0
		await connection.launch( app )
		if presses:
			self.hub.spawn( self._choose_profile( connection , profile , presses , mine ) )

	async def _choose_profile( self , connection: Connection , profile: int , presses: int , mine: int ) -> None:
		with suppress( DeviceError ):
			await disney.choose( connection , profile , presses , lambda: mine == self._touched and self.connection is connection )

	async def _wake_up( self ) -> None:
		if self.state[ "power" ] is False and "turn_on" in self.state[ "can" ]:
			await self.hub.connection( self.id ).set_power( True )
			until = time.monotonic() + WAKE_SECONDS
			while self.state[ "power" ] is False and time.monotonic() < until:
				await asyncio.sleep( 0.2 )

	async def _start_opened( self , before: tuple[ Any , ... ] ) -> None:
		until = time.monotonic() + START_SECONDS
		while time.monotonic() < until:
			await asyncio.sleep( 0.5 )
			if self._playing_state() == PLAYING and self._playing_from() != before:
				return
		if ( self.state[ "app" ] or {} ).get( "id" ) != MUSIC_APP or "select" not in self.state[ "can" ]:
			return
		with suppress( DeviceError ):
			await self.hub.connection( self.id ).press( "select" , "tap" )

	def _playing_from( self ) -> tuple[ Any , ... ]:
		playing = self.state[ "playing" ] or {}
		return tuple( playing.get( key ) for key in ( "title" , "artist" , "collection" , "queue_total" ) )

	async def _shuffle_when_started( self , before: tuple[ Any , ... ] ) -> None:
		"""A link opens at its first song, and only what plays can be
		shuffled: so then, and on to the next so the first is any of them."""
		until = time.monotonic() + SHUFFLE_SECONDS
		with suppress( DeviceError ):
			while time.monotonic() < until:
				await asyncio.sleep( 0.5 )
				if self._playing_state() != PLAYING or self._playing_from() == before or "shuffle" not in self.state[ "can" ]:
					continue
				connection = self.hub.connection( self.id )
				if not self.state[ "playing" ].get( "shuffle" ):
					await connection.set_shuffle( True )
					await asyncio.sleep( 1 )
					await connection.press( "next" , "tap" )
				return

	# -- staying connected -------------------------------------------------

	async def _run( self ) -> None:
		tries = 0
		while True:
			self._wake.clear()
			if self.status != OFFLINE:
				self._say( CONNECTING , "" )
			address = self.address()
			self._over = over = asyncio.Event()
			why = ""
			try:
				target = Target( address , self.record[ "kind" ] , self.identifier() , dict( self.credentials ) )
				connection = await driver_for( self.record[ "kind" ] ).connect( target , self._heard , lambda reason , ended=over: ended.set() )
			except NeedsPairingError as error:
				self._say( UNPAIRED , str( error ) )
				await self._wake.wait()
				tries = 0
				continue
			except DeviceError as error:
				why = str( error )
			except Exception as error:  # noqa: BLE001 -- one device's trouble must not end its link
				print( f"[devices] {self.name}: {type(error).__name__} while connecting" , flush=True )
				why = "could not connect"
			else:
				began = time.monotonic()
				self._connected( connection , address )
				try:
					await over.wait()
				finally:
					self.connection = None
					with suppress( Exception ):
						await connection.close()
				self.recorder.pause()
				if self._renewed:
					# Ended on purpose, to come back with what is new.
					self._renewed , tries = False , 0
					self._say( CONNECTING , "" )
					continue
				# One that keeps dropping at once is not worth rushing back to.
				tries = 0 if time.monotonic() - began > 30 else tries
				why = "the connection was lost"
			self._offline( why )
			wait = BACKOFF[ min( tries , len( BACKOFF ) - 1 ) ]
			tries += 1
			with suppress( TimeoutError ):
				await asyncio.wait_for( self._wake.wait() , wait )

	def _say( self , status: str , error: str ) -> None:
		if ( status , error ) != ( self.status , self.error ):
			self.status , self.error = status , error
			self.hub.tell()

	def _connected( self , connection: Connection , address: str ) -> None:
		self.connection = connection
		self.info = connection.info
		self.state = connection.state()
		self._settled = self._playing_state()
		self._quiet_until = time.monotonic() + QUIET_SECONDS
		self._gone_since , self._reported_lost = None , False
		for each in self.headphones():
			self._learn( each )
		if address != self.record[ "address" ]:
			self.record = { ** self.record , "address": address }
			self.hub.later( lambda store: devices.moved( store , self.id , address ) )
		self._say( CONNECTED , "" )
		self.recorder.heard()
		self.hub.tell()

	def _offline( self , why: str ) -> None:
		now = time.monotonic()
		if self._gone_since is None:
			self._gone_since = now
		if now - self._gone_since > LOST_SECONDS and not self._reported_lost:
			self._reported_lost = True
			self.hub.emit_webhook( webhook_models.EVENT_DEVICE_LOST , { "device_id": self.id , "device": self.name , "reason": why } )
		self._say( OFFLINE , why )

	async def close( self ) -> None:
		if self._settling is not None:
			self._settling.cancel()
		self.recorder.pause()
		connection , self.connection = self.connection , None
		self.task.cancel()
		with suppress( asyncio.CancelledError , Exception ):
			await self.task
		if connection is not None:
			with suppress( Exception ):
				await connection.close()

	# -- what it reports ---------------------------------------------------

	def _playing_state( self ) -> str:
		playing = self.state[ "playing" ]
		return playing[ "state" ] if playing else IDLE

	def headphones( self , outputs: list[ dict[ str , str ] ] | None = None ) -> list[ dict[ str , str ] ]:
		"""The outputs that are somebody's headphones: not the device itself,
		and not a speaker on the network."""
		outputs = self.state[ "outputs" ] if outputs is None else outputs
		own = { self.record[ "identifier" ] , self.identifier() }
		names = { self.name , self.hub.discovery.name_of( self.record[ "identifier" ] ) }
		return [
			each for index , each in enumerate( outputs )
			if index > 0 and each[ "id" ].upper() not in own and each[ "name" ] not in names
			and not self.hub.discovery.speaker( each[ "id" ] , each[ "name" ] )
		]

	def _learn( self , output: dict[ str , str ] ) -> None:
		if models.ADDRESS.fullmatch( output[ "id" ].upper() ):
			self.hub.headphones.learn( output[ "id" ].upper() , output[ "name" ] )

	def _heard( self , changed: dict[ str , Any ] ) -> None:
		if self.connection is None:
			# Between connecting and _connected: state() has it already.
			return
		before = self.state
		self.state = { ** before , ** changed }
		if "outputs" in changed and before[ "outputs" ]:
			had = { each[ "id" ]: each for each in self.headphones( before[ "outputs" ] ) }
			has = { each[ "id" ]: each for each in self.headphones() }
			for identifier in has.keys() - had.keys():
				self._learn( has[ identifier ] )
				self._event( automations.HEADPHONES_ON , self.hub.headphones.arrived( self , identifier.upper() ) , headphones=has[ identifier ][ "name" ] )
			for identifier in had.keys() - has.keys():
				self._event( automations.HEADPHONES_OFF , self.hub.headphones.left( self , identifier.upper() ) , headphones=had[ identifier ][ "name" ] )
		if "power" in changed and None not in ( before[ "power" ] , changed[ "power" ] ):
			self._event( automations.POWER_ON if changed[ "power" ] else automations.POWER_OFF )
		if changed.get( "app" ) and ( before[ "app" ] or {} ).get( "id" ) != changed[ "app" ][ "id" ]:
			self._event( automations.APP_OPENED )
		if changed.get( "front" ) and before.get( "front" ) != changed[ "front" ]:
			self._event( automations.APP_FRONT , app=changed[ "front" ] )
		if "playing" in changed or "app" in changed:
			self.recorder.heard()
			self._settle()
		self.hub.tell()

	def _settle( self ) -> None:
		if self._settling is not None:
			self._settling.cancel()
			self._settling = None
		if self._playing_state() != self._settled:
			self._settling = asyncio.get_running_loop().call_later( SETTLE_SECONDS , self._has_settled )

	def _has_settled( self ) -> None:
		self._settling = None
		state = self._playing_state()
		if state != self._settled:
			self._settled = state
			playing = self.state[ "playing" ] or {}
			self._event( STATE_EVENTS[ state ] , title=playing.get( "title" , "" ) )

	def expect( self , *kinds: str ) -> None:
		"""An automation is about to cause these: hearing of them soon is its
		own echo, and sets nothing off."""
		until = time.monotonic() + ECHO_SECONDS
		for kind in kinds:
			self._expected[ kind ] = until

	def _event( self , kind: str , rules: bool = True , app: str = "" , ** detail: Any ) -> None:
		"""rules is whether automations may hear of it. app is the one it is about,
		when that is not the one that plays."""
		if time.monotonic() < self._quiet_until:
			return
		self.hub.headphones.heard( self , kind )
		echo = self._expected.pop( kind , 0 ) > time.monotonic()
		plays = self.state[ "app" ] or {}
		event = Event( kind , self.id , self.name , app or plays.get( "id" , "" ) , utc_now() , detail )
		if kind in WEBHOOK_EVENTS:
			self.hub.emit_webhook( WEBHOOK_EVENTS[ kind ] , { "device_id": self.id , "device": self.name , "app": plays.get( "name" , "" ) , ** detail } )
		if rules and not echo:
			self.hub.rules.heard( event )


@dataclass
class _PairingSession:
	device_id: str
	protocol: str
	pairing: Pairing
	expiry: asyncio.TimerHandle


class Hub:
	def __init__( self , manager: instances.Manager , settings: config_live.Holder , dispatcher: webhooks.Dispatcher , notifier: changes.Notifier , logger: logs.Logger ) -> None:
		self.manager , self.settings = manager , settings
		self.dispatcher , self.notifier , self.logger = dispatcher , notifier , logger
		self.links: dict[ str , Link ] = {}
		self.discovery = Discovery( self._found )
		self.rules = rules.Rules( self )
		self.headphones = Headphones( self )
		self.loop: asyncio.AbstractEventLoop | None = None
		self._pairings: dict[ str , _PairingSession ] = {}
		self._writes: queue.SimpleQueue[ Callable[ [ Store ] , object ] ] = queue.SimpleQueue()
		self._writing: asyncio.Task[ None ] | None = None
		self._changing = asyncio.Lock()
		self._telling: asyncio.TimerHandle | None = None
		self._tasks: set[ asyncio.Task[ Any ] ] = set()
		settings.on_change( self._settings_changed )

	# -- whose devices -----------------------------------------------------

	def scope( self ) -> str:
		"""The instance the devices are kept in, or "" when it is not there:
		devices.instance, or the first one."""
		wanted = self.settings.get().devices.instance
		active = [ row.iid for row in self.manager.active() ]
		return ( wanted if wanted in active else "" ) if wanted else ( active[ 0 ] if active else "" )

	# -- starting and stopping ---------------------------------------------

	async def start( self ) -> None:
		self.loop = asyncio.get_running_loop()
		await self.sync()

	async def stop( self ) -> None:
		await self._close_all()
		for task in list( self._tasks ):
			task.cancel()
		if self._telling is not None:
			self._telling.cancel()
		# What the links had left to write: the last minute of a film.
		for _try in range( 3 ):
			if self._writing is not None and not self._writing.done():
				with suppress( Exception ):
					await asyncio.wait_for( asyncio.shield( self._writing ) , 5 )
				await asyncio.sleep( 0 )
		self.loop = None

	async def _close_all( self ) -> None:
		for device_id in list( self._pairings ):
			await self.cancel_pairing( device_id )
		links = list( self.links.values() )
		self.links.clear()
		await asyncio.gather( *( link.close() for link in links ) )
		await self.discovery.stop()

	def _settings_changed( self , old: Any , new: Any ) -> None:
		if old.devices != new.devices and self.loop is not None:
			with suppress( RuntimeError ):
				self.loop.call_soon_threadsafe( lambda: self.spawn( self.sync() ) )

	def spawn( self , work: Coroutine[ Any , Any , Any ] ) -> asyncio.Task[ Any ]:
		task = asyncio.get_running_loop().create_task( work )
		self._tasks.add( task )
		task.add_done_callback( self._tasks.discard )
		return task

	async def sync( self ) -> None:
		"""Make the links match the database: after starting, after any edit
		to a device, and after the switch in the settings is turned."""
		async with self._changing:
			if not self.settings.get().devices.enabled or not self.scope():
				await self._close_all()
				return
			try:
				await self.discovery.start()
			except OSError as error:
				# No multicast here. Devices with a known address still work.
				print( f"[devices] cannot listen for devices: {error}" , flush=True )
			records , keys , self.headphones.known = await run_abandonable( self._read )
			for device_id in self.links.keys() - records.keys():
				await self.links.pop( device_id ).close()
			for device_id , record in records.items():
				link = self.links.get( device_id )
				if link is None:
					self.links[ device_id ] = Link( self , record , keys[ device_id ] )
				else:
					link.renew( record , keys[ device_id ] )
			self.tell()

	def _read( self ) -> tuple[ dict[ str , Record ] , dict[ str , dict[ str , str ] ] , dict[ str , Record ] ]:
		with self.manager.borrow( self.scope() ) as store:
			records = { record[ "id" ]: record for record in house.listed( store , BUCKET_DEVICES ) }
			return records , { key: devices.credentials_of( store , record ) for key , record in records.items() } , Headphones.read( store )

	def _found( self , found: Found ) -> None:
		for link in self.links.values():
			if link.connection is None and self.discovery.current( link.record[ "identifier" ] , link.record[ "group_id" ] ) is found:
				link.wake()
		self.tell()

	# -- telling -----------------------------------------------------------

	def tell( self , topic: str = TOPIC ) -> None:
		if topic != TOPIC:
			self.notifier.tell_everyone( topic )
			return
		if self._telling is None and self.loop is not None:
			self._telling = self.loop.call_later( TELL_SECONDS , self._told )

	def _told( self ) -> None:
		self._telling = None
		self.notifier.tell_everyone( TOPIC )

	def later( self , write: Callable[ [ Store ] , object ] ) -> None:
		"""Write to the devices' instance from the event loop, without waiting
		for it. Writes happen in the order they were handed in."""
		self._writes.put( write )
		if self._writing is None or self._writing.done():
			self._writing = asyncio.get_running_loop().create_task( run_abandonable( self._write ) )
			self._writing.add_done_callback( self._written )

	def _written( self , task: asyncio.Task[ None ] ) -> None:
		if not task.cancelled() and task.exception() is not None:
			print( f"[devices] could not write: {task.exception()!r}" , flush=True )
		# Handed in while the last one was finishing.
		if not self._writes.empty() and self._writing is task:
			self._writing = asyncio.get_running_loop().create_task( run_abandonable( self._write ) )
			self._writing.add_done_callback( self._written )

	def _write( self ) -> None:
		scope = self.scope()
		while True:
			try:
				write = self._writes.get_nowait()
			except queue.Empty:
				return
			if not scope:
				continue
			try:
				with self.manager.borrow( scope ) as store:
					write( store )
			except Exception as error:  # noqa: BLE001 -- the next write still happens
				print( f"[devices] could not write: {type(error).__name__}: {error}" , flush=True )

	async def read[ T ]( self , ask: Callable[ [ Store ] , T ] ) -> T:
		"""Read from the devices' instance, from the event loop."""

		def run() -> T:
			with self.manager.borrow( self.scope() ) as store:
				return ask( store )

		return await run_abandonable( run )

	def emit_webhook( self , event: str , data: dict[ str , Any ] ) -> None:
		self.later( lambda store: self.dispatcher.emit( store , event , data ) )

	def log( self , message: str , detail: dict[ str , Any ] ) -> None:
		self.logger.system( logs.LEVEL_INFO , message , detail )

	# -- for the routes, from their worker threads ---------------------------

	def call[ T ]( self , work: Callable[ [] , Coroutine[ Any , Any , T ] ] , seconds: float = CALL_SECONDS ) -> T:
		"""Run work on the event loop and wait for its answer. Anything that
		goes wrong is a DeviceError."""
		loop = self.loop
		if loop is None:
			raise NotConnectedError( "the devices are switched off" )

		async def bounded() -> T:
			return await asyncio.wait_for( work() , seconds )

		try:
			return asyncio.run_coroutine_threadsafe( bounded() , loop ).result( seconds + 5 )
		except TimeoutError:
			raise DeviceError( "the device did not answer in time" ) from None

	def link( self , device_id: str ) -> Link:
		link = self.links.get( device_id )
		if link is None or link.connection is None:
			raise NotConnectedError()
		return link

	def connection( self , device_id: str ) -> Connection:
		link = self.links.get( device_id )
		if link is None or link.connection is None:
			raise NotConnectedError()
		return link.connection

	# -- pairing -----------------------------------------------------------

	async def begin_pairing( self , device_id: str , protocol: str ) -> None:
		link = self.links.get( device_id )
		if link is None:
			raise NotConnectedError()
		driver = driver_for( link.record[ "kind" ] )
		if protocol not in driver.protocols( link.record[ "kind" ] ):
			raise PairingError( "this device is not paired that way" )
		await self.cancel_pairing( device_id )
		pairing = await driver.pair( Target( link.address() , link.record[ "kind" ] , link.identifier() , dict( link.credentials ) ) , protocol )
		expiry = asyncio.get_running_loop().call_later( PAIRING_SECONDS , lambda: self.spawn( self.cancel_pairing( device_id ) ) )
		self._pairings[ device_id ] = _PairingSession( device_id , protocol , pairing , expiry )

	async def finish_pairing( self , device_id: str , pin: str ) -> tuple[ str , str ]:
		"""The protocol paired and the key the device gave. Right or wrong, a
		PIN is good for one try."""
		session = self._pairings.pop( device_id , None )
		if session is None:
			raise PairingError( "that PIN has expired -- start again for a new one" )
		session.expiry.cancel()
		try:
			return session.protocol , await session.pairing.finish( pin )
		finally:
			with suppress( Exception ):
				await session.pairing.close()

	async def cancel_pairing( self , device_id: str ) -> None:
		session = self._pairings.pop( device_id , None )
		if session is not None:
			session.expiry.cancel()
			with suppress( Exception ):
				await session.pairing.close()
