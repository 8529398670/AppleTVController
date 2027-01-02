"""Enhance Dialogue: the presses, and when they stop."""
import unittest
from types import SimpleNamespace
from typing import Any
from unittest import mock

from app.devices import enhance
from app.devices.driver import DeviceError , NotSupportedError
from app.devices.hub import Link

# Apple's player.
OPEN = [ "up" , "left" , "left" , "left" , "right" , "select" , "select" ]


def state( app: str = "com.apple.TVWatchList" , playing: str = "playing" , media: str = "video" ) -> dict[ str , Any ]:
	return { "app": { "id": app , "name": "" } , "playing": { "state": playing , "media": media } }


class EnhanceTest( unittest.IsolatedAsyncioTestCase ):
	def setUp( self ) -> None:
		for name in ( "STEP_SECONDS" , "TRACK_SECONDS" , "HIDDEN_SECONDS" ):
			patch = mock.patch.object( enhance , name , 0 )
			patch.start()
			self.addCleanup( patch.stop )

	def link( self , after: int = -1 , then: Any = None ) -> tuple[ Link , list[ str ] ]:
		"""One whose TV has something happen after that many presses."""
		pressed: list[ str ] = []
		link = Link.__new__( Link )
		link.record , link.state = { "id": "tv" } , state()

		async def press( button: str , _action: str ) -> None:
			pressed.append( button )
			if len( pressed ) == after:
				then( link )

		link.connection = SimpleNamespace( press=press )  # type: ignore[assignment]
		link.hub = SimpleNamespace( connection=lambda _id: link.connection )  # type: ignore[assignment]
		return link , pressed

	async def test_the_presses( self ) -> None:
		for level , moves in ( ( "enhance_more" , [ "up" , "up" , "up" ] ) , ( "enhance" , [ "up" , "up" , "up" , "down" ] ) , ( "off" , [ "down" , "down" , "down" ] ) ):
			with self.subTest( level ):
				link , pressed = self.link()
				await link.enhance_dialogue( level )
				self.assertEqual( pressed , OPEN + moves + [ "select" , "menu" ] )

	async def test_prime_video( self ) -> None:
		for level , downs in ( ( "enhance_more" , 2 ) , ( "enhance" , 1 ) , ( "off" , 0 ) ):
			with self.subTest( level ):
				link , pressed = self.link()
				link.state = state( "com.amazon.aiv.AIVApp" )
				await link.enhance_dialogue( level )
				self.assertEqual( pressed , [ "down" ] * 2 + [ "right" ] * 5 + [ "select" ] + [ "right" ] * 3 + [ "select" ] + [ "up" ] * 3 + [ "down" ] * downs + [ "select" , "menu" ] )

	def test_the_apps( self ) -> None:
		for app , wanted in ( ( "com.apple.TVWatchList" , True ) , ( "com.adrise.tubitv" , True ) , ( "com.amazon.aiv.AIVApp" , True ) , ( "com.tcm.tcm" , False ) ):
			now = state( app )
			self.assertEqual( enhance.possible( now[ "app" ] , now[ "playing" ] ) , wanted , app )

	async def test_it_stops( self ) -> None:
		for what , then in (
			( "a press" , lambda link: link.touched() ) ,
			( "another app" , lambda link: setattr( link , "state" , state( "com.disney.disneyplus" , "paused" ) ) ) ,
			( "another player" , lambda link: setattr( link , "state" , state( "com.amazon.aiv.AIVApp" ) ) ) ,
			( "the connection" , lambda link: setattr( link , "connection" , None ) ) ,
		):
			with self.subTest( what ):
				link , pressed = self.link( 3 , then )
				with self.assertRaises( DeviceError ):
					await link.enhance_dialogue( "off" )
				self.assertEqual( pressed , OPEN[ :3 ] )
				self.assertFalse( link._enhancing )

	async def test_nothing_is_pressed( self ) -> None:
		for now in ( state( "com.netflix.Netflix" ) , state( playing="paused" ) , state( media="music" ) , { "app": None , "playing": None } ):
			with self.subTest( now ):
				link , pressed = self.link()
				link.state = now
				with self.assertRaises( NotSupportedError ):
					await link.enhance_dialogue( "off" )
				self.assertEqual( pressed , [] )

	async def test_one_at_a_time( self ) -> None:
		for busy in ( "_walking" , "_enhancing" ):
			with self.subTest( busy ):
				link , pressed = self.link()
				setattr( link , busy , True )
				with self.assertRaises( DeviceError ):
					await link.enhance_dialogue( "off" )
				self.assertEqual( pressed , [] )

	async def test_it_waits_for_the_controls_to_go( self ) -> None:
		link , _pressed = self.link()
		link.touched()
		waits: list[ float ] = []

		async def sleep( seconds: float ) -> None:
			waits.append( seconds )

		with mock.patch.object( enhance , "HIDDEN_SECONDS" , 6 ) , mock.patch( "app.devices.hub.asyncio.sleep" , sleep ):
			await link.enhance_dialogue( "off" )
		self.assertAlmostEqual( waits[ 0 ] , 6 , delta=0.5 )


if __name__ == "__main__":
	unittest.main()
