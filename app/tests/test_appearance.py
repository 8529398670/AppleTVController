"""Light and dark mode, and the sound fading out as a sleep timer ends."""
import unittest
from types import SimpleNamespace
from typing import Any
from unittest import mock

from pyatv.protocols.mrp import messages , protobuf

from app.core.db import BUCKET_DEVICES
from app.devices import runner , schedules
from app.devices.apple import AppleConnection
from app.devices.driver import KIND_APPLE_TV , KIND_HOMEPOD , DeviceError , NotSupportedError
from app.models import house , steps
from app.models.house import HouseError
from app.tests.route_support import RoutesTestCase


class AppearanceTest( unittest.IsolatedAsyncioTestCase ):
	async def test_light_and_dark( self ) -> None:
		for light in ( True , False ):
			sent = mock.AsyncMock( return_value={ "_c": {} } )
			connection = AppleConnection.__new__( AppleConnection )
			connection.atv = SimpleNamespace( apps=SimpleNamespace( main_instance=SimpleNamespace( api=SimpleNamespace( _send_command=sent ) ) ) )
			await connection.set_appearance( light )
			sent.assert_awaited_once_with( "ToggleSystemAppearance" , { "SystemAppearanceLight": light } )

	async def test_without_the_companion_pairing( self ) -> None:
		connection = AppleConnection.__new__( AppleConnection )
		connection.atv = SimpleNamespace()
		with self.assertRaises( NotSupportedError ):
			await connection.set_appearance( True )


class FadeTest( unittest.IsolatedAsyncioTestCase ):
	def connection( self , answer: Any , kind: str = KIND_APPLE_TV ) -> tuple[ AppleConnection , mock.AsyncMock ]:
		sent = mock.AsyncMock( return_value=answer )
		connection = AppleConnection.__new__( AppleConnection )
		connection.target = SimpleNamespace( kind=kind )
		connection.atv = SimpleNamespace( metadata=SimpleNamespace( main_instance=SimpleNamespace( psm=SimpleNamespace( protocol=SimpleNamespace( send_and_receive=sent ) ) ) ) )
		return connection , sent

	async def test_it_waits_for_the_fade_and_the_pause( self ) -> None:
		for said , waited in ( ( 1000 , 2.0 ) , ( 600000 , 4.0 ) ):
			answer = messages.create( protobuf.ProtocolMessage.AUDIO_FADE_RESPONSE_MESSAGE )
			protobuf.extract_inner( answer ).fadeDuration = said
			connection , sent = self.connection( answer )
			with mock.patch( "app.devices.apple.asyncio.sleep" , mock.AsyncMock() ) as slept:
				await connection.fade_out()
			slept.assert_awaited_once_with( waited )
			request = sent.await_args.args[ 0 ]
			self.assertEqual( ( request.type , protobuf.extract_inner( request ).fadeType ) , ( protobuf.ProtocolMessage.AUDIO_FADE_MESSAGE , 0 ) )

	async def test_what_cannot_fade( self ) -> None:
		with self.assertRaises( DeviceError ):
			await self.connection( messages.create( protobuf.ProtocolMessage.UNKNOWN_MESSAGE ) )[ 0 ].fade_out()
		with self.assertRaises( NotSupportedError ):
			await self.connection( None , KIND_HOMEPOD )[ 0 ].fade_out()


class SleepTimerTest( unittest.IsolatedAsyncioTestCase ):
	def setUp( self ) -> None:
		patch = mock.patch.object( runner , "GAP_SECONDS" , 0 )
		patch.start()
		self.addCleanup( patch.stop )
		self.done: list[ Any ] = []

	async def fire( self , soft: bool | None , doing: str = "playing" , sleep: bool = True , refuses: bool = False ) -> list[ Any ]:
		self.done = []

		async def fade_out() -> None:
			self.done.append( "fade" )
			if refuses:
				raise DeviceError( "no" )

		async def set_power( on: bool ) -> None:
			self.done.append( on )

		connection = SimpleNamespace( fade_out=fade_out , set_power=set_power )
		record = {} if soft is None else { "soft_sleep": soft }
		link = SimpleNamespace( id="tv" , name="Den" , record=record , connection=connection , expect=mock.Mock() , touched=mock.Mock() , state={ "power": True , "playing": { "state": doing } , "can": [ "turn_off" ] } )
		hub = SimpleNamespace( links={ "tv": link } , connection=lambda _id: connection , later=mock.Mock() , tell=mock.Mock() , log=mock.Mock() )
		await schedules.fire( hub , { "id": "s" , "name": "Sleep timer" , "sleep": sleep , "device_id": "tv" , "steps": [ { "type": "power" , "on": False , "device_id": "tv" } ] } )  # type: ignore[arg-type]
		self.assertEqual( hub.log.call_args.args[ 1 ][ "result" ] , runner.OK )
		return self.done

	async def test_when_it_fades( self ) -> None:
		self.assertEqual( await self.fire( True ) , [ "fade" , False ] )
		self.assertEqual( await self.fire( True , refuses=True ) , [ "fade" , False ] , "it is switched off all the same" )

	async def test_when_it_does_not( self ) -> None:
		self.assertEqual( await self.fire( None ) , [ False ] , "added before there was such a setting" )
		self.assertEqual( await self.fire( False ) , [ False ] )
		self.assertEqual( await self.fire( True , doing="paused" ) , [ False ] , "nothing plays" )
		self.assertEqual( await self.fire( True , sleep=False ) , [ False ] , "a schedule of somebody's own" )


class StepTest( unittest.IsolatedAsyncioTestCase ):
	async def test_it_is_done( self ) -> None:
		chosen = mock.AsyncMock()
		connection = SimpleNamespace( set_appearance=chosen )
		link = SimpleNamespace( id="tv" , connection=connection , expect=mock.Mock() , state={ "can": [ "appearance" ] , "playing": None } )
		for mode in steps.APPEARANCES:
			await runner._step( SimpleNamespace( connection=lambda _id: connection ) , link , { "type": "appearance" , "mode": mode } )  # type: ignore[arg-type]
		self.assertEqual( [ each.args for each in chosen.await_args_list ] , [ ( True , ) , ( False , ) ] )


class RoutesTest( RoutesTestCase ):
	def test_the_setting_and_the_step( self ) -> None:
		tv = house.create( self.store , BUCKET_DEVICES , {
			"name": "Den" , "kind": "apple_tv" , "model": "" , "identifier": "A" , "group_id": "" , "address": "192.0.2.1" ,
			"manual": True , "credentials": "" , "paired": [] , "favorites": [] , "apps": [] ,
		} , None , 9 )[ "id" ]
		path = f"/api/devices/{tv}"
		self.assertIs( self.call( "GET" , path , cookie=self.user_cookie )[ 1 ][ "soft_sleep" ] , False )
		browser = self.sign_in( self.user.id )
		for on in ( True , False ):
			status , reply = self.send( browser , path + "/soft-sleep" , on=on )
			self.assertEqual( ( status , reply[ "soft_sleep" ] ) , ( 200 , on ) )
		self.assertEqual( self.send( browser , "/api/devices/none/soft-sleep" , on=True )[ 0 ] , 404 )
		self.assertEqual( self.send( browser , path + "/appearance" , mode="blue" )[ 0 ] , 400 )
		wanted = [ { "type": "appearance" , "mode": "dark" , "device_id": tv } ]
		self.assertEqual( steps.check( self.store , wanted , False ) , wanted )
		for wrong in ( {} , { "mode": "blue" } ):
			with self.assertRaises( HouseError ):
				steps.check( self.store , [ { "type": "appearance" , ** wrong } ] , False )


if __name__ == "__main__":
	unittest.main()
