"""Answering who is watching, and leaving a film that already plays alone."""
import unittest
from unittest import mock

from app.core.db import BUCKET_DEVICES
from app.devices import disney
from app.models import house
from app.tests.route_support import RoutesTestCase

PLAYS = "https://tv.apple.com/us/movie/moana/umc.cmc.1?action=play"


class FakeTv:
	"""Disney+ has a player after player_at presses of OK."""

	def __init__( self , front: str = disney.APP , player_at: int = 1 ) -> None:
		self._front , self.player_at = front , player_at
		self.pressed: list[ str ] = []

	def front( self ) -> str:
		return self._front

	def has_player( self , app: str ) -> bool:
		return app == disney.APP and self.pressed.count( "select" ) >= self.player_at

	async def press( self , button: str , _action: str ) -> None:
		self.pressed.append( button )


class ChooseTest( unittest.IsolatedAsyncioTestCase ):
	def setUp( self ) -> None:
		for name , value in ( ( "FRONT_SECONDS" , 0.05 ) , ( "ASKED_SECONDS" , 0.03 ) , ( "AGAIN_SECONDS" , 0.03 ) , ( "STEP_SECONDS" , 0 ) , ( "LOOK_SECONDS" , 0.005 ) ):
			patch = mock.patch.object( disney , name , value )
			patch.start()
			self.addCleanup( patch.stop )

	async def chosen( self , tv: FakeTv , profile: int = 1 , presses: int = 2 , wanted: bool = True ) -> list[ str ]:
		await disney.choose( tv , profile , presses , lambda: wanted )  # type: ignore[arg-type]
		return tv.pressed

	async def test_one_ok_for_the_first_profile( self ) -> None:
		self.assertEqual( await self.chosen( FakeTv() ) , [ "select" ] )

	async def test_another_profile_is_counted_from_the_left( self ) -> None:
		self.assertEqual( await self.chosen( FakeTv() , 3 ) , [ "right" , "right" , "select" ] )

	async def test_a_lost_ok_is_sent_again( self ) -> None:
		self.assertEqual( await self.chosen( FakeTv( player_at=2 ) , 2 ) , [ "right" , "select" , "left" , "right" , "select" ] )
		self.assertEqual( await self.chosen( FakeTv( player_at=9 ) , 1 , 1 ) , [ "select" ] )

	async def test_nothing_is_pressed( self ) -> None:
		self.assertEqual( await self.chosen( FakeTv( player_at=0 ) ) , [] , "it is past the question" )
		self.assertEqual( await self.chosen( FakeTv( front="com.apple.TVWatchList" ) ) , [] , "another app is in front" )
		self.assertEqual( await self.chosen( FakeTv() , wanted=False ) , [] , "somebody took over" )


class LinksTest( unittest.TestCase ):
	def test_which_links( self ) -> None:
		for link , presses in (
			( PLAYS , 2 ) , ( PLAYS.replace( "play" , "open" ) , 0 ) ,
			( "https://www.disneyplus.com/browse/entity-1" , 2 ) , ( "https://www.disneyplus.com/play/1" , 2 ) ,
			( "https://www.disneyplus.com/home" , 1 ) ,
			( "https://notdisneyplus.com/play/1" , 0 ) , ( disney.APP , 0 ) , ( "https://[" , 0 ) ,
		):
			self.assertEqual( disney.tries( link ) , presses , link )


class RoutesTest( RoutesTestCase ):
	def test_the_setting( self ) -> None:
		# As one added before there was such a setting.
		tv = house.create( self.store , BUCKET_DEVICES , {
			"name": "Den" , "kind": "apple_tv" , "model": "" , "identifier": "A" , "group_id": "" , "address": "192.0.2.1" ,
			"manual": True , "credentials": "" , "paired": [] , "favorites": [] , "apps": [] ,
		} , None , 9 )[ "id" ]
		path = f"/api/devices/{tv}"
		self.assertEqual( self.call( "GET" , path , cookie=self.user_cookie )[ 1 ][ "disney_profile" ] , 0 )
		browser = self.sign_in( self.user.id )
		status , reply = self.send( browser , path + "/disney-profile" , profile=2 )
		self.assertEqual( ( status , reply[ "disney_profile" ] ) , ( 200 , 2 ) )
		self.assertEqual( self.send( browser , path + "/disney-profile" , profile=8 )[ 0 ] , 400 )
		self.assertEqual( self.send( browser , "/api/devices/none/disney-profile" , profile=1 )[ 0 ] , 404 )
