"""The Up Next list: read from the TV's archives, and its pictures."""
import plistlib
import unittest
from types import SimpleNamespace
from typing import Any
from unittest import mock

from app.core.db import BUCKET_DEVICES
from app.devices import up_next
from app.devices.apple import AppleConnection
from app.models import house
from app.tests.route_support import RoutesTestCase

LINK = "https://tv.apple.com/us/episode/pilot/umc.cmc.ep1?showId=umc.cmc.show1&action=play"
PICTURE = "https://is1-ssl.mzstatic.com/image/thumb/a/{w}x{h}KF.TVALC03.{f}?color=000000"


def packed( about: dict[ str , Any ] , **entry: Any ) -> bytes:
	"""An entry as the TV archives it: every value is a number that points into
	one list, and an address is an object of its own."""
	objects: list[ Any ] = [ "$null" ]

	def put( value: Any ) -> plistlib.UID:
		if value is None:
			return plistlib.UID( 0 )
		objects.append( value )
		return plistlib.UID( len( objects ) - 1 )

	inside = put( { key: put( value ) if isinstance( value , str ) or value is None else value for key , value in about.items() } )
	link = put( { "NS.base": plistlib.UID( 0 ) , "NS.relative": put( entry.pop( "actionURL" , LINK ) ) } )
	root = put( { "mediaInfo": inside , "actionURL": link , ** { key: put( value ) for key , value in entry.items() } } )
	return plistlib.dumps( { "$archiver": "NSKeyedArchiver" , "$version": 100000 , "$top": { "root": root } , "$objects": objects } , fmt=plistlib.FMT_BINARY )


EPISODE = { "title": "Stick" , "identifier": "umc.cmc.ep1" , "kind": 1 , "seasonNumber": 1 , "episodeNumber": 4.0 , "imageURLTemplate": PICTURE }


class ReadTest( unittest.IsolatedAsyncioTestCase ):
	def setUp( self ) -> None:
		up_next._pictures.clear()
		up_next._kept.clear()

	def test_an_entry( self ) -> None:
		self.assertEqual( up_next.read( packed( EPISODE , progress=0.25 , timeRemaining=1620.4 , reason="Continue" ) ) , {
			"id": "umc.cmc.ep1" , "title": "Stick" , "kind": "episode" , "season": 1 , "episode": 4 , "reason": "Continue" ,
			"progress": 0.25 , "left": 1620 , "link": LINK , "plays": True , "picture": True ,
		} )
		film = up_next.read( packed( { "title": "Darling" , "identifier": "umc.cmc.m1" , "kind": 2 , "seasonNumber": None } , actionURL="https://tv.apple.com/us/movie/darling/umc.cmc.m1?" , progress=None ) )
		assert film is not None
		self.assertEqual( ( film[ "kind" ] , film[ "season" ] , film[ "progress" ] , film[ "left" ] , film[ "plays" ] , film[ "picture" ] ) , ( "movie" , None , None , None , False , False ) )

	def test_what_cannot_be_shown_is_left_out( self ) -> None:
		for raw in ( b"" , b"bplist00nonsense" , packed( { "title": "No id" } ) , packed( { ** EPISODE , "identifier": "../x" } ) , packed( EPISODE , actionURL="file:///etc/passwd" ) ):
			self.assertIsNone( up_next.read( raw ) )

	async def test_pictures_come_from_apple_only( self ) -> None:
		for template in ( "http://is1-ssl.mzstatic.com/a" , "https://mzstatic.com.example.org/a" , "https://127.0.0.1/a" , "https://[bad" ):
			entry = up_next.read( packed( { ** EPISODE , "imageURLTemplate": template } ) )
			assert entry is not None
			self.assertFalse( entry[ "picture" ] , template )
		self.assertIsNone( await up_next.picture( "umc.cmc.ep1" ) )
		up_next.read( packed( EPISODE ) )
		with mock.patch.object( up_next , "_fetch" , return_value=( b"jpeg" , "image/jpeg" ) ) as fetch:
			for _again in range( 2 ):
				self.assertEqual( await up_next.picture( "umc.cmc.ep1" ) , ( b"jpeg" , "image/jpeg" ) )
			fetch.assert_awaited_once_with( "https://is1-ssl.mzstatic.com/image/thumb/a/480x270KF.TVALC03.jpg?color=000000" )
			fetch.side_effect = OSError()
			up_next._kept.clear()
			self.assertIsNone( await up_next.picture( "umc.cmc.ep1" ) )

	async def test_a_page_from_the_tv( self ) -> None:
		answers = [ { "_c": { "UpNextInfosKey": [ packed( EPISODE ) , b"?" ] , "PaginationTokenKey": "1::umc.cmc.ep1::15" } } , { "_c": { "UpNextInfosKey": [] , "PaginationTokenKey": "1::x::30" } } , {} ]
		api = SimpleNamespace( _send_command=mock.AsyncMock( side_effect=answers ) )
		connection = AppleConnection.__new__( AppleConnection )
		connection.atv = SimpleNamespace( apps=SimpleNamespace( main_instance=SimpleNamespace( api=api ) ) )
		rows , after = await connection.up_next( "" )
		self.assertEqual( ( [ each[ "title" ] for each in rows ] , after ) , ( [ "Stick" ] , "1::umc.cmc.ep1::15" ) )
		self.assertEqual( await connection.up_next( after ) , ( [] , "" ) )
		self.assertEqual( await connection.up_next( after ) , ( [] , "" ) )
		self.assertEqual( [ each.args for each in api._send_command.await_args_list ][ :2 ] , [ ( "FetchUpNextInfoEvent" , {} ) , ( "FetchUpNextInfoEvent" , { "PaginationTokenKey": after } ) ] )


class RoutesTest( RoutesTestCase ):
	def test_the_routes( self ) -> None:
		tv = house.create( self.store , BUCKET_DEVICES , { "name": "Den" , "kind": "apple_tv" } , None , 9 )[ "id" ]
		path = f"/api/devices/{tv}/up-next"
		self.assertEqual( self.call( "GET" , path + "?after=a%20b" , cookie=self.user_cookie )[ 0 ] , 400 )
		# It is not connected.
		self.assertEqual( self.call( "GET" , path , cookie=self.user_cookie )[ 0 ] , 409 )
		self.assertEqual( self.call( "GET" , path + "/umc.cmc.unknown/picture" , cookie=self.user_cookie )[ 0 ] , 404 )
		self.assertEqual( self.call( "GET" , "/api/devices/none/up-next" , cookie=self.user_cookie )[ 0 ] , 404 )
