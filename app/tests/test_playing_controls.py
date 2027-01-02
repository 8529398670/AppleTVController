"""The app in front, the audio language, and fast forward and rewind."""
import plistlib
import time
import unittest
from datetime import datetime , timezone
from types import SimpleNamespace
from typing import Any
from unittest import mock

from pyatv.protocols.mrp import messages , protobuf

from app.core.db import BUCKET_DEVICES
from app.devices import caption_track
from app.devices.apple import HOME_APP , AppleConnection
from app.devices.driver import DeviceError , NotSupportedError , blank_state
from app.devices.hub import Link
from app.models import automations , house
from app.tests.route_support import RoutesTestCase

COMMANDS = protobuf.CommandInfo_pb2
ENGLISH = protobuf.LanguageOption( type=0 , languageTag="en" , displayName="English" )
DESCRIBED = protobuf.LanguageOption( type=0 , languageTag="en" , displayName="English AD" , characteristics=[ "public.accessibility.describes-video" ] )
SPANISH = protobuf.LanguageOption( type=0 , languageTag="es" , displayName="Spanish" )
SUBTITLES = protobuf.LanguageOption( type=1 , languageTag="es" , displayName="Spanish" )


def connection( offers: list[ Any ] | None = None , refuses: bool = False , rate: float = 1 ) -> tuple[ AppleConnection , list[ Any ] ]:
	sent: list[ Any ] = []

	async def send( request: Any ) -> Any:
		sent.append( protobuf.extract_inner( request ) )
		answer = messages.create( protobuf.SEND_COMMAND_RESULT_MESSAGE )
		status = protobuf.HandlerReturnStatus
		protobuf.extract_inner( answer ).handlerReturnStatus = status.CommandFailed if refuses else status.Success
		return answer

	found = AppleConnection.__new__( AppleConnection )
	playing = SimpleNamespace( supported_commands=offers or [] , metadata=SimpleNamespace( playbackRate=rate ) )
	found._players = lambda: SimpleNamespace( protocol=SimpleNamespace( send_and_receive=send ) , playing=playing )
	item = SimpleNamespace( currentLanguageOptions=[ ENGLISH , SUBTITLES ] , availableLanguageOptions=[ SimpleNamespace( languageOptions=[ ENGLISH , DESCRIBED , SPANISH ] ) , SimpleNamespace( languageOptions=[ SUBTITLES ] ) ] )
	found._queue = mock.AsyncMock( return_value=[ item ] )
	return found , sent


class AudioLanguageTest( unittest.IsolatedAsyncioTestCase ):
	async def test_only_what_is_heard_is_listed( self ) -> None:
		heard = await connection()[ 0 ].sounds()
		self.assertEqual( [ ( each[ "language" ] , each[ "name" ] , each[ "on" ] ) for each in heard ] , [ ( "en" , "English" , True ) , ( "en" , "English AD" , False ) , ( "es" , "Spanish" , False ) ] )
		self.assertEqual( len( { each[ "id" ] for each in heard } ) , 3 )

	async def test_nothing_listed( self ) -> None:
		found , sent = connection()
		found._queue = mock.AsyncMock( return_value=[] )
		self.assertEqual( await found.sounds() , [] )
		with self.assertRaises( NotSupportedError ):
			await found.set_sound( caption_track.name( SPANISH ) )
		self.assertEqual( sent , [] )

	async def test_choosing_one( self ) -> None:
		found , sent = connection()
		await found.set_sound( caption_track.name( SPANISH ) )
		self.assertEqual( [ each.command for each in sent ] , [ COMMANDS.EnableLanguageOption ] )
		self.assertEqual( sent[ 0 ].options.languageOption , caption_track.archive( SPANISH ) )

	async def test_the_one_that_is_on_and_one_that_is_not_there( self ) -> None:
		found , sent = connection()
		await found.set_sound( caption_track.name( ENGLISH ) )
		with self.assertRaises( NotSupportedError ):
			await found.set_sound( caption_track.name( SUBTITLES ) )
		self.assertEqual( sent , [] )

	async def test_a_refusal( self ) -> None:
		with self.assertRaisesRegex( DeviceError , "refused" ):
			await connection( refuses=True )[ 0 ].set_sound( caption_track.name( SPANISH ) )


class ScanTest( unittest.IsolatedAsyncioTestCase ):
	offer = protobuf.CommandInfo( command=COMMANDS.ChangePlaybackRate , enabled=True , supportedRates=[ -96 , -48 , -24 , -8 , 8 , 24 , 48 , 96 ] )

	async def test_speeds( self ) -> None:
		found , sent = connection( [ self.offer ] )
		for speed in ( 8 , -96 , 1 ):
			await found.scan( speed )
		self.assertEqual( [ ( each.command , each.options.playbackRate ) for each in sent ] , [ ( COMMANDS.ChangePlaybackRate , 8 ) , ( COMMANDS.ChangePlaybackRate , -96 ) , ( COMMANDS.Play , 0 ) ] )

	async def test_what_cannot( self ) -> None:
		for offers , speed in ( ( [] , 8 ) , ( [ self.offer ] , 2 ) ):
			found , sent = connection( offers )
			with self.assertRaises( NotSupportedError ):
				await found.scan( speed )
			self.assertEqual( sent , [] )

	def test_the_speed_it_goes_at( self ) -> None:
		for rate , speed in ( ( 1 , 1 ) , ( 0 , 1 ) , ( 24 , 24 ) , ( -48 , -48 ) ):
			self.assertEqual( connection( rate=rate )[ 0 ]._speed() , speed )


def shelf( name: str ) -> dict[ str , bytes ]:
	return { "TopShelfItemsKey": plistlib.dumps( { "$objects": [ "$null" , name ] } , fmt=plistlib.FMT_BINARY ) }


class FrontTest( unittest.IsolatedAsyncioTestCase ):
	async def test_it_is_heard( self ) -> None:
		found = AppleConnection.__new__( AppleConnection )
		found._front , found._fronted = "" , mock.Mock()
		found.heard = mock.Mock()
		await found._heard_front( shelf( HOME_APP ) )
		self.assertEqual( found.front() , HOME_APP )
		await found._heard_front( {} )
		self.assertEqual( found.front() , HOME_APP )
		found.heard.assert_called_once_with()

	def link( self ) -> tuple[ Link , list[ Any ] ]:
		events: list[ Any ] = []
		link = Link.__new__( Link )
		link.record , link.connection , link.recorder = { "id": "tv" , "name": "Den" } , SimpleNamespace() , mock.Mock()
		link.hub = SimpleNamespace( rules=SimpleNamespace( heard=events.append ) , headphones=mock.Mock() , tell=mock.Mock() , emit_webhook=mock.Mock() )
		link.state = { ** blank_state() , "app": { "id": "com.plays" , "name": "Plays" } }
		link._quiet_until , link._expected , link._settling , link._settled = 0.0 , {} , None , "idle"
		return link , events

	def test_it_sets_off_automations( self ) -> None:
		link , events = self.link()
		for name in ( "com.one" , "com.one" , HOME_APP ):
			link._heard( { "front": name } )
		self.assertEqual( [ ( each.kind , each.app ) for each in events ] , [ ( automations.APP_FRONT , "com.one" ) , ( automations.APP_FRONT , HOME_APP ) ] )

	def test_an_automation_does_not_hear_itself( self ) -> None:
		link , events = self.link()
		link._expected = { automations.APP_FRONT: time.monotonic() + 5 }
		link._heard( { "front": "com.one" } )
		self.assertEqual( events , [] )

	def test_which_app( self ) -> None:
		record = { "enabled": True , "trigger": automations.APP_FRONT , "device_id": "" , "app": HOME_APP , "after": "" , "before": "" , "days": [] , "zone": "UTC" }
		now = datetime.now( timezone.utc )
		self.assertTrue( automations.applies( record , automations.APP_FRONT , "tv" , HOME_APP , now ) )
		self.assertFalse( automations.applies( record , automations.APP_FRONT , "tv" , "com.one" , now ) )
		self.assertFalse( automations.applies( record , automations.APP_OPENED , "tv" , HOME_APP , now ) )


class RoutesTest( RoutesTestCase ):
	def setUp( self ) -> None:
		super().setUp()
		self.device = house.create( self.store , BUCKET_DEVICES , {
			"name": "Den" , "kind": "apple_tv" , "model": "" , "identifier": "AA" , "group_id": "" , "address": "192.0.2.1" , "manual": True ,
			"credentials": "" , "paired": [ "airplay" , "companion" ] , "favorites": [] , "apps": [ { "id": "com.one" , "name": "One" } ] ,
		} , None , 9 )[ "id" ]

	def test_the_app_in_front( self ) -> None:
		client = self.sign_in( self.owner.id )
		for name , power , said in (
			( "" , True , None ) , ( HOME_APP , True , { "id": HOME_APP , "name": "Home" } ) , ( "com.one" , None , { "id": "com.one" , "name": "One" } ) ,
			( "com.two" , True , { "id": "com.two" , "name": "com.two" } ) , ( "com.one" , False , None ) ,
		):
			link = SimpleNamespace( state={ ** blank_state() , "front": name , "power": power } , connection=object() , address=lambda: "" , status="connected" , error="" , info={} , headphones=lambda: [] )
			with mock.patch.dict( self.app.state.devices.links , { self.device: link } , clear=True ):
				self.assertEqual( self.get( client , f"/api/devices/{self.device}" )[ 1 ][ "front" ] , said )

	def test_who_may( self ) -> None:
		owner = self.sign_in( self.owner.id )
		for path , body in ( ( "scan" , { "speed": 8 } ) , ( "audio-language" , { "id": "x" } ) ):
			path = f"/api/devices/{self.device}/{path}"
			self.assertEqual( self.call( "POST" , path , body=body )[ 0 ] , 404 )
			self.assertEqual( self.send( owner , path , ** body )[ 0 ] , 409 )
		self.assertEqual( self.send( owner , f"/api/devices/{self.device}/scan" , speed=2 )[ 0 ] , 400 )
		self.assertEqual( self.call( "GET" , f"/api/devices/{self.device}/audio-languages" , cookie=self.user_cookie )[ 0 ] , 409 )


if __name__ == "__main__":
	unittest.main()
