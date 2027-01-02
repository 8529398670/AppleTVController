"""The people and songs of a title, as the TV sends them."""
import json
import plistlib
import unittest
from types import SimpleNamespace
from typing import Any
from unittest import mock

from app.core.db import BUCKET_DEVICES
from app.devices import scene , up_next
from app.devices.apple import AppleConnection
from app.devices.driver import blank_state
from app.models import house
from app.tests.route_support import RoutesTestCase

PICTURE = "https://is1-ssl.mzstatic.com/image/thumb/abc/{w}x{h}bb.{f}"
ENTITIES = {
	"/m/b": { "id": "umc.cpc.b" , "type": "Person" , "title": "Later Person" , "subtitle": "Role B" , "url": "https://elsewhere.example/b" } ,
	"/m/a": { "id": "umc.cpc.a" , "type": "Person" , "title": "First Person" , "subtitle": "Role A" , "url": "https://tv.apple.com/us/person/a/umc.cpc.a" , "image": { "url": PICTURE } } ,
	"/m/never": { "id": "umc.cpc.n" , "type": "Person" , "title": "Never There" } ,
	"/v/s": { "id": "123" , "type": "Song" , "mediaApiData": { "name": "A Song" , "artistName": "A Singer" , "url": "https://music.apple.com/us/album/a-song/1?i=123" , "artwork": { "url": PICTURE } } } ,
	"/v/x": { "id": "9" , "type": "Trivia" } ,
}
OCCURRENCES = {
	"video": { "frames": [
		{ "start": 60000 , "end": 70000 , "entities": [ "/m/a" , "/m/b" ] } , { "start": 10000 , "end": 20500 , "entities": [ "/m/a" , "/v/x" ] } , { "start": 21000 , "end": 30000 , "entities": [ "/m/a" ] } ,
	] } ,
	"audio": { "framesByLocales": [
		{ "locales": [ "de" ] , "frames": [ { "start": 1000 , "end": 2000 , "entities": [ "/v/s" ] } ] } ,
		{ "locales": [ "en" ] , "frames": [ { "start": 5000 , "end": 9000 , "entities": [ "/v/s" ] } ] } ,
	] } ,
}


def timed( entities: Any = ENTITIES , occurrences: Any = OCCURRENCES ) -> bytes:
	return json.dumps( { "data": { "timedMetadata": { "entities": entities , "occurrences": occurrences } } } ).encode()


def info( raw: Any , ** metadata: Any ) -> dict[ str , Any ]:
	return { "rawTimedMetadata": raw , "metadata": { "canonicalID": "umc.1" , "title": "A Show" , "episodeTitle": "Pilot" , "seasonNumber": 1 , "episodeNumber": 2 , "audioLanguage": "en-US" , ** metadata } }


def archived( found: dict[ str , Any ] ) -> dict[ str , bytes ]:
	"""The way the TV packs it."""
	objects: list[ Any ] = [ "$null" ]

	def add( value: Any ) -> plistlib.UID:
		if value is None:
			return plistlib.UID( 0 )
		objects.append( { key: add( each ) for key , each in value.items() } if isinstance( value , dict ) else value )
		return plistlib.UID( len( objects ) - 1 )

	root = add( found )
	return { scene.FIELD: plistlib.dumps( { "$archiver": "NSKeyedArchiver" , "$objects": objects , "$top": { "root": root } , "$version": 100000 } , fmt=plistlib.FMT_BINARY ) }


class ReadTest( unittest.TestCase ):
	def test_people_and_songs( self ) -> None:
		found = scene.read( info( timed() ) )
		assert found is not None
		self.assertEqual( [ found[ key ] for key in ( "title" , "episode_title" , "season" , "episode" ) ] , [ "A Show" , "Pilot" , 1 , 2 ] )
		self.assertEqual( [ ( each[ "name" ] , each[ "detail" ] , each[ "picture" ] , each[ "times" ] ) for each in found[ "people" ] ] , [
			( "First Person" , "Role A" , True , [ [ 10.0 , 30.0 ] , [ 60.0 , 70.0 ] ] ) , ( "Later Person" , "Role B" , False , [ [ 60.0 , 70.0 ] ] ) ,
		] )
		self.assertEqual( [ each[ "link" ] for each in found[ "people" ] ] , [ "https://tv.apple.com/us/person/a/umc.cpc.a" , "" ] )
		self.assertEqual( [ ( each[ "name" ] , each[ "detail" ] , each[ "times" ] ) for each in found[ "songs" ] ] , [ ( "A Song" , "A Singer" , [ [ 5.0 , 9.0 ] ] ) ] )
		self.assertIn( "umc.cpc.a" , up_next._pictures )

	def test_the_language_it_is_heard_in( self ) -> None:
		for language , start in ( ( "de" , 1.0 ) , ( "fr" , 5.0 ) , ( None , 5.0 ) ):
			found = scene.read( info( timed() , audioLanguage=language ) )
			assert found is not None
			self.assertEqual( found[ "songs" ][ 0 ][ "times" ][ 0 ][ 0 ] , start )

	def test_nothing_to_read( self ) -> None:
		for raw in ( None , b"" , b"{}" , b"[1]" , timed( {} , {} ) , timed( ENTITIES , {} ) , timed( ENTITIES , { "video": { "frames": [ { "start": "x" } ] } } ) ):
			self.assertIsNone( scene.read( info( raw ) ) )

	def test_what_it_is_about( self ) -> None:
		self.assertIsNone( scene.title_of( { "playbackState": 1 } ) )
		self.assertEqual( scene.title_of( info( None ) ) , "umc.1" )
		self.assertEqual( scene.title_of( info( None , canonicalID=None , title="" ) ) , "" )


class HeardTest( unittest.IsolatedAsyncioTestCase ):
	async def test_it_is_kept_until_another_title( self ) -> None:
		connection = AppleConnection.__new__( AppleConnection )
		connection._titled , connection._scene = "" , None
		connection.heard = mock.Mock()
		for message , told , known in (
			( info( None ) , 0 , False ) ,
			( info( timed() ) , 1 , True ) ,
			( info( timed() ) , 1 , True ) ,
			( info( None ) , 1 , True ) ,
			( { "playbackState": 1 } , 1 , True ) ,
			( info( None , canonicalID="umc.2" ) , 2 , False ) ,
			( info( None , canonicalID=None , title="" ) , 2 , False ) ,
		):
			await connection._heard_scene( archived( message ) )
			self.assertEqual( ( connection.heard.call_count , connection.scene() is not None ) , ( told , known ) )
		await connection._heard_scene( {} )
		await connection._heard_scene( { scene.FIELD: b"no" } )


class RoutesTest( RoutesTestCase ):
	def test_the_scene( self ) -> None:
		device = house.create( self.store , BUCKET_DEVICES , {
			"name": "Den" , "kind": "apple_tv" , "model": "" , "identifier": "AA" , "group_id": "" , "address": "192.0.2.1" , "manual": True ,
			"credentials": "" , "paired": [] , "favorites": [] , "apps": [] ,
		} , None , 9 )[ "id" ]
		path , known = f"/api/devices/{device}/scene" , scene.read( info( timed() ) )
		self.assertEqual( self.call( "GET" , path )[ 0 ] , 404 )
		self.assertEqual( self.call( "GET" , path , cookie=self.user_cookie )[ 0 ] , 409 )
		for found , status in ( ( None , 409 ) , ( known , 200 ) ):
			link = SimpleNamespace( state=blank_state() , connection=SimpleNamespace( scene=lambda found=found: found ) )
			with mock.patch.dict( self.app.state.devices.links , { device: link } , clear=True ):
				said , reply = self.call( "GET" , path , cookie=self.user_cookie )
			self.assertEqual( said , status )
		self.assertEqual( [ each[ "name" ] for each in reply[ "people" ] ] , [ "First Person" , "Later Person" ] )


if __name__ == "__main__":
	unittest.main()
