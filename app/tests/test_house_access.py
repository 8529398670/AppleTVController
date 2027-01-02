"""Every signed-in user may change everything about the house; a viewer
nothing. And what an Apple TV is handed for a pasted link."""
from __future__ import annotations

import asyncio
import json
import plistlib
import unittest
from types import SimpleNamespace
from typing import Any
from unittest import mock

from pyatv.const import KeyboardFocusState
from pyatv.protocols.mrp import messages , protobuf

from app.devices import caption_track , collection , noise_control , runner , siri
from app.devices.apple import HOME_APP , AppleConnection , front_app , tv_link
from app.devices import page , prime , spotify , tcm , twitch
from app.devices.driver import DeviceError , NotSupportedError
from app.devices import headphones as rules
from app.devices.hub import Link , opens_music
from app.core.db import BUCKET_DEVICES
from app.models import automations , headphones , house , users
from app.models.devices import clean_app
from app.models.house import HouseError
from app.tests.route_support import RoutesTestCase

REAL_WAIT = asyncio.wait_for
SCHEDULE = { "name": "Morning" , "time": "07:30" , "days": [ 0 , 2 ] , "zone": "UTC" , "enabled": False , "steps": [ { "type": "wait" , "seconds": 1 } ] }


class HouseAccessTest( RoutesTestCase ):
	def post( self , cookie: str , path: str , **body: object ) -> tuple[ int , dict ]:
		return self.call( "POST" , path , cookie=cookie , body={ "csrf_token": self.csrf( cookie ) , **body } )

	def test_a_user_keeps_schedules( self ) -> None:
		status , made = self.post( self.user_cookie , "/api/schedules" , **SCHEDULE )
		self.assertIn( status , ( 200 , 201 ) , made )
		self.assertEqual( self.post( self.user_cookie , f"/api/schedules/{made['id']}/delete" )[ 0 ] , 200 )
		self.assertEqual( self.post( self.user_cookie , f"/api/schedules/{made['id']}/restore" )[ 0 ] , 200 )

	def test_a_step_that_asks_siri( self ) -> None:
		status , made = self.post( self.user_cookie , "/api/scenes" , name="Music" , icon="film" , steps=[ { "type": "siri" , "text": "  Play   Yesterday " } ] )
		self.assertEqual( ( status , made.get( "steps" ) ) , ( 200 , [ { "type": "siri" , "text": "Play Yesterday" } ] ) , made )
		for step in ( { "type": "siri" } , { "type": "siri" , "text": " " } , { "type": "siri" , "text": "a" * 201 } ):
			self.assertEqual( self.post( self.user_cookie , "/api/scenes" , name="Music" , icon="film" , steps=[ step ] )[ 0 ] , 400 , step )

	def test_a_user_reaches_the_devices_and_a_viewer_changes_nothing( self ) -> None:
		viewer = self.session( users.create_user( self.store , "Vi" , users.ROLE_VIEWER ).id )
		self.assertEqual( self.call( "GET" , "/api/devices/found" , cookie=self.user_cookie )[ 0 ] , 200 )
		# No such device, rather than not allowed.
		self.assertEqual( self.post( self.user_cookie , "/api/devices/none/rename" , name="Den" )[ 0 ] , 404 )
		self.assertEqual( self.post( viewer , "/api/devices/none/rename" , name="Den" )[ 0 ] , 403 )
		self.assertEqual( self.post( viewer , "/api/schedules" , **SCHEDULE )[ 0 ] , 403 )

	def test_the_films_on_tcm( self ) -> None:
		def film( number: int , title: str , genre: str , end: str = "2099-01-01T00:00:00Z" ) -> dict:
			return { "pageAlias": { "pagePath": f"/watchtcm/titles/{number}" } , "title": { "full": title } , "releaseYear": 1940 + number , "releaseDate": f"{1940 + number}-01-01" , "genres": [ genre ] , "offeringDates": { "startDate": f"2027-01-0{number}T00:00:00Z" , "endDate": end } }

		made = [ film( 3 , "Zulu" , "War" ) , film( 2 , "adam's Rib" , "Comedy" ) , film( 1 , "Gone" , "War" , "2000-01-01T00:00:00Z" ) , {} ]
		answer = mock.MagicMock()
		answer.__enter__.return_value.read.return_value = json.dumps( { "data": { "search": made } } ).encode()
		clock = mock.Mock( return_value=1000.0 )

		def ids( query: str = "" ) -> list[ str ]:
			status , said = self.call( "GET" , "/api/tcm/films" + query , cookie=self.user_cookie )
			self.assertEqual( status , 200 , said )
			self.assertEqual( said[ "total" ] , len( said[ "films" ] ) )
			return [ each[ "id" ] for each in said[ "films" ] ]

		with mock.patch.object( tcm , "FILMS" , tcm.Films() ) , mock.patch.object( tcm.time , "monotonic" , clock ) , mock.patch.object( tcm.urllib.request , "urlopen" , side_effect=OSError ) as asked:
			self.assertEqual( self.call( "GET" , "/api/tcm/films" , cookie=self.user_cookie )[ 0 ] , 409 )
			asked.side_effect = None
			asked.return_value = answer
			asked.reset_mock()
			self.assertEqual( ids() , [ "3" , "2" ] )
			self.assertEqual( ids( "?sort=a_to_z" ) , [ "2" , "3" ] )
			self.assertEqual( ids( "?sort=old_to_new" ) , [ "2" , "3" ] )
			self.assertEqual( ids( "?genre=comedy" ) , [ "2" ] )
			self.assertEqual( ids( "?q=ZUL" ) , [ "3" ] )
			self.assertEqual( asked.call_count , 1 )
			# An hour on it asks again, and keeps what it had when nothing comes.
			clock.return_value += tcm.KEEP_SECONDS
			asked.side_effect = OSError
			self.assertEqual( ids() , [ "3" , "2" ] )
			self.assertEqual( ids() , [ "3" , "2" ] )
			self.assertEqual( asked.call_count , 2 )
			# Signed out, there is nothing here, as for every route of the house.
			self.assertEqual( self.call( "GET" , "/api/tcm/films" )[ 0 ] , 404 )

	def test_every_instance_shares_the_house( self ) -> None:
		_instance , store , canary = self.second_instance()
		member = self.session( users.create_user( store , "Mo" , users.ROLE_USER ).id , store )
		viewer = self.session( users.create_user( store , "Vi" , users.ROLE_VIEWER ).id , store )
		made = self.post( self.owner_cookie , "/api/schedules" , **SCHEDULE )[ 1 ]
		for cookie in ( member , viewer , self.control_cookie ):
			self.assertTrue( self.call( "GET" , "/api/me" , cookie=cookie )[ 1 ][ "devices_enabled" ] )
			for path in ( "devices" , "devices/found" , "scenes" , "automations" , "headphones" , "history" ):
				self.assertEqual( self.call( "GET" , "/api/" + path , cookie=cookie )[ 0 ] , 200 , path )
			self.assertEqual( [ each[ "id" ] for each in self.call( "GET" , "/api/schedules" , cookie=cookie )[ 1 ][ "schedules" ] ] , [ made[ "id" ] ] )
		self.assertEqual( self.post( viewer , f"/api/schedules/{made['id']}/delete" )[ 0 ] , 403 )
		# What one deletes another puts back, the owner's too.
		self.assertEqual( self.post( self.owner_cookie , f"/api/schedules/{made['id']}/delete" )[ 0 ] , 200 )
		self.assertEqual( self.post( member , f"/api/schedules/{made['id']}/restore" )[ 0 ] , 200 )
		self.assertEqual( self.post( member , f"/api/schedules/{made['id']}/delete" )[ 0 ] , 200 )
		self.assertEqual( self.call( "GET" , "/api/schedules" , cookie=self.owner_cookie )[ 1 ][ "schedules" ] , [] )
		# Nothing else crosses over.
		self.assertNotIn( canary , str( self.call( "GET" , "/api/admin/users" , cookie=self.owner_cookie )[ 1 ] ) )

	def test_a_default_device_is_ones_own( self ) -> None:
		device = house.create( self.store , BUCKET_DEVICES , { "name": "Den" } , None , 9 )
		self.assertEqual( self.post( self.user_cookie , "/api/account/default-device" , device_id="none" )[ 0 ] , 404 )
		self.assertEqual( self.post( self.user_cookie , "/api/account/default-device" , device_id=device[ "id" ] )[ 0 ] , 200 )
		self.assertEqual( self.call( "GET" , "/api/me" , cookie=self.user_cookie )[ 1 ][ "default_device" ] , device[ "id" ] )
		self.assertEqual( self.call( "GET" , "/api/me" , cookie=self.admin_cookie )[ 1 ][ "default_device" ] , "" )

	def test_headphones_and_their_settings( self ) -> None:
		viewer = self.session( users.create_user( self.store , "Vi" , users.ROLE_VIEWER ).id )
		tv = house.create( self.store , BUCKET_DEVICES , { "name": "Den" , "kind": "apple_tv" } , None , 9 )[ "id" ]
		pod = house.create( self.store , BUCKET_DEVICES , { "name": "Pod" , "kind": "homepod" } , None , 9 )[ "id" ]
		self.assertEqual( self.post( viewer , "/api/headphones" , name="Pods" , address="34:0e:22:00:00:01" )[ 0 ] , 403 )
		self.assertEqual( self.post( self.user_cookie , "/api/headphones" , name="Pods" , address="192.168.1.2" )[ 0 ] , 400 )
		status , pair = self.post( self.user_cookie , "/api/headphones" , name="Pods" , address="34-0e-22-00-00-01" )
		self.assertEqual( status , 200 , pair )
		self.assertEqual( ( pair[ "address" ] , pair[ "connected_to" ] , pair[ "held_until" ] ) , ( "34:0E:22:00:00:01" , "" , None ) )
		self.assertEqual( { key: pair[ key ] for key in headphones.SETTINGS } , headphones.SETTINGS )
		self.assertEqual( self.post( self.user_cookie , "/api/headphones" , name="Again" , address="34:0E:22:00:00:01" )[ 0 ] , 400 )
		path = f"/api/headphones/{pair['id']}"
		# Nothing by itself without a TV to do it on, and a HomePod is none.
		for wanted in ( { "on_play": True } , { "device_id": pod } , { "device_id": "none" } , { "limit": 0 } ):
			self.assertEqual( self.post( self.user_cookie , path , ** { "enabled": True , ** wanted } )[ 0 ] , 400 , wanted )
		status , changed = self.post( self.user_cookie , path , enabled=True , device_id=tv , bring_back=True , limit=5 , version=pair[ "version" ] )
		self.assertEqual( ( status , changed[ "device_id" ] , changed[ "bring_back" ] , changed[ "limit" ] ) , ( 200 , tv , True , 5 ) )
		self.assertEqual( self.post( self.user_cookie , path , enabled=False , version=pair[ "version" ] )[ 0 ] , 409 )
		self.assertEqual( self.post( self.user_cookie , path + "/disconnect" )[ 0 ] , 409 )
		self.assertEqual( self.post( self.user_cookie , path + "/delete" )[ 0 ] , 200 )
		self.assertEqual( self.call( "GET" , "/api/headphones" , cookie=viewer )[ 1 ][ "headphones" ] , [] )
		self.assertEqual( self.post( self.user_cookie , path + "/restore" )[ 1 ][ "limit" ] , 5 )
		# Heard with again in the meantime, they are not put back twice.
		self.post( self.user_cookie , path + "/delete" )
		headphones.remember( self.store , "34:0E:22:00:00:01" , "Her AirPods" )
		self.assertNotEqual( self.post( self.user_cookie , path + "/restore" )[ 0 ] , 200 )
		self.assertEqual( [ each[ "name" ] for each in self.call( "GET" , "/api/headphones" , cookie=viewer )[ 1 ][ "headphones" ] ] , [ "Her AirPods" ] )

	def test_signed_out_there_are_no_devices( self ) -> None:
		self.assertEqual( self.call( "GET" , "/api/devices" )[ 0 ] , 404 )


class WholeHouseTest( unittest.IsolatedAsyncioTestCase ):
	async def test_a_link_plays_on_every_homepod( self ) -> None:
		rows = [
			{ "id": "self" , "kind": "apple_tv" , "outputs": [ "TV" ] } , { "id": "pair" , "kind": "homepod" , "outputs": [ "L" , "R" ] } ,
			{ "id": "den" , "kind": "apple_tv" , "outputs": [ "DEN" ] } , { "id": "gone" , "kind": "homepod" , "outputs": [] } ,
		]
		done: list[ object ] = []
		connection = SimpleNamespace( set_outputs=mock.AsyncMock( side_effect=done.append ) , launch=mock.AsyncMock( side_effect=done.append ) )
		link = Link.__new__( Link )
		link.record , link.state = { "id": "tv" } , { "power": True , "can": [] , "playing": None }
		link.hub = SimpleNamespace( connection=lambda _id: connection , headphones=mock.Mock() )  # type: ignore[assignment]
		with mock.patch.object( Link , "speakers" , lambda _self: rows ) , mock.patch.object( Link , "worn" , lambda _self: [] ):
			await link.launch( "x:y" , [ "homepods" ] )
			await link.launch( "x:y" , [ "everywhere" ] )
			await link.launch( "x:y" , [] )
		self.assertEqual( done , [ [ "L" , "R" ] , "x:y" , [ "TV" , "L" , "R" , "DEN" ] , "x:y" , "x:y" ] )

	async def test_an_opened_album_is_started_once( self ) -> None:
		self.assertTrue( opens_music( "https://music.apple.com/us/album/this-was/1450519020" ) )
		self.assertFalse( opens_music( "https://music.apple.com/us/artist/jethro-tull/166122" ) )
		self.assertFalse( opens_music( "https://www.youtube.com/playlist?list=x" ) )
		for app , wanted in ( ( "com.apple.TVMusic" , [ ( "select" , "tap" ) ] ) , ( "com.google.ios.youtube" , [] ) ):
			done: list[ object ] = []
			connection = SimpleNamespace( press=mock.AsyncMock( side_effect=lambda *pressed: done.append( pressed ) ) )
			link = Link.__new__( Link )
			link.record , link.state = { "id": "tv" } , { "can": [ "select" ] , "playing": None , "app": { "id": app } }
			link.hub = SimpleNamespace( connection=lambda _id: connection )  # type: ignore[assignment]
			with mock.patch( "app.devices.hub.START_SECONDS" , 0 ):
				await link._start_opened( link._playing_from() )
			self.assertEqual( done , wanted )

	def test_what_is_a_twitch_channel( self ) -> None:
		for link in ( "https://www.twitch.tv/exbc" , "https://twitch.tv/exbc/?x=1" , "https://m.twitch.tv/exbc" , "twitch://stream/exbc" , "twitch://open?stream=exbc" , "https://player.twitch.tv/?channel=exbc" ):
			self.assertEqual( twitch.channel( link ) , "exbc" , link )
		for link in ( "https://www.twitch.tv/" , "https://www.twitch.tv/directory" , "https://www.twitch.tv/videos/12" , "https://nottwitch.tv/exbc" , "tv.twitch" , "https://music.apple.com/us/album/x/1" ):
			self.assertEqual( twitch.channel( link ) , "" , link )

	async def test_a_twitch_channel_is_searched_for( self ) -> None:
		for opens in ( True , False ):
			done: list[ object ] = []
			link = Link.__new__( Link )
			link.record , link.state = { "id": "tv" } , { "power": True , "can": [] , "playing": None , "typing": False }

			async def press( button: str , _action: str , done: list[ object ] = done , link: Link = link , opens: bool = opens ) -> None:
				done.append( button )
				if button == "select":
					link.state[ "typing" ] = opens and done.count( "select" ) == 2

			connection = SimpleNamespace( press=press , launch=mock.AsyncMock( side_effect=done.append ) , write_text=mock.AsyncMock( side_effect=lambda text , _mode , done=done: done.append( "type " + text ) ) , text=mock.AsyncMock( return_value="exbc" ) )
			link.hub = SimpleNamespace( connection=lambda _id , connection=connection: connection )  # type: ignore[assignment]
			with mock.patch( "app.devices.twitch.asyncio.sleep" , mock.AsyncMock() ) , mock.patch.object( twitch , "KEYBOARD_SECONDS" , 0 ):
				if opens:
					await link.launch( "https://www.twitch.tv/exbc" , [] )
					self.assertEqual( done[ done.index( "type exbc" ): ] , [ "type exbc" , "down" , "down" , "down" , "right" , "select" , "right" , "select" , "select" ] )
				else:
					with self.assertRaises( NotSupportedError ):
						await link.launch( "https://www.twitch.tv/exbc" , [] )
					self.assertFalse( any( str( each ).startswith( "type" ) for each in done ) )
			self.assertEqual( done[ :3 ] , [ "menu" , "home" , "tv.twitch" ] )
			self.assertFalse( link._walking )

	def test_a_prime_video_link_as_its_app_takes_it( self ) -> None:
		gti = "amzn1.dv.gti.7f2c3f38-4c78-4e29-85bb-a6429c765787"
		wanted = f"https://app.primevideo.com/detail?gti={gti}"
		for link , read in (
			( "https://www.primevideo.com/detail/0KRGHGZCHKS920ZQGY5LBRF7MA/ref=x?y=1" , "https://www.primevideo.com/detail/0KRGHGZCHKS920ZQGY5LBRF7MA" ) ,
			( "https://www.primevideo.com/-/de/detail/The-Boys/0KRGHGZCHKS920ZQGY5LBRF7MA" , "https://www.primevideo.com/detail/0KRGHGZCHKS920ZQGY5LBRF7MA" ) ,
			( "https://www.amazon.com/gp/video/detail/B0CN4GGGQ2?ref=x" , "https://www.primevideo.com/detail/B0CN4GGGQ2" ) ,
		):
			with mock.patch.object( page , "read" , return_value=f'{{"pageTitleId":"{gti}"}}' ) as asked:
				self.assertEqual( prime.app_link( link ) , wanted )
				asked.assert_called_once_with( read )
		with mock.patch.object( page , "read" ) as asked:
			self.assertEqual( prime.app_link( f"https://watch.amazon.com/detail?gti={gti}&x=1" ) , wanted )
			for other in ( "https://www.amazon.com/dp/B0CN4GGGQ2" , "https://notprimevideo.com/detail/0KRGHGZCHKS920ZQGY5LBRF7MA" , "com.amazon.aiv.AIVApp" , "https://www.netflix.com/title/1" ):
				self.assertEqual( prime.app_link( other ) , other )
			asked.assert_not_called()
		with mock.patch.object( page , "read" , side_effect=OSError ) , self.assertRaises( DeviceError ):
			prime.app_link( "https://www.primevideo.com/detail/0KRGHGZCHKS920ZQGY5LBRF7MA" )

	def test_what_is_a_tcm_film( self ) -> None:
		for link in ( "https://www.tcm.com/watchtcm/titles/72685" , "https://tcm.com/watchtcm/titles/72685/?x=1" ):
			self.assertEqual( tcm.film_id( link ) , "72685" , link )
		for link in ( "https://www.tcm.com/watchtcm/films" , "https://nottcm.com/watchtcm/titles/1" , "tcm://titles/1" , "com.tcm.tcm" ):
			self.assertEqual( tcm.film_id( link ) , "" , link )

	def test_the_shortest_way_to_a_film( self ) -> None:
		rows = [ { "id": str( each ) , "title": f"{( each * 37 ) % 100:02}" } for each in range( 100 ) ]
		self.assertEqual( tcm.way_to( rows , rows[ 8 ] ) , ( 0 , 8 ) )
		by_title = { row[ "title" ]: row for row in rows }
		self.assertEqual( tcm.way_to( rows , by_title[ "01" ] ) , ( tcm.A_TO_Z , 1 ) )
		self.assertEqual( tcm.way_to( rows , by_title[ "98" ] ) , ( tcm.Z_TO_A , 1 ) )
		# One of two with the same title is only looked for where its place is known.
		rows[ 99 ][ "title" ] = rows[ 98 ][ "title" ]
		self.assertEqual( tcm.way_to( rows , rows[ 99 ] ) , ( 0 , 99 ) )

	async def test_a_tcm_film_is_walked_to( self ) -> None:
		rows = [ { "id": str( each ) , "title": f"Film {each}" , "expires_at": "2099" } for each in range( 9 ) ]
		for plays , error in ( ( "film 8!" , "" ) , ( "Film 3" , "instead of" ) , ( "" , "did not start" ) ):
			done: list[ str ] = []
			link = Link.__new__( Link )
			link.record , link.state = { "id": "tv" } , { "power": True , "can": [] , "playing": None , "app": None }

			async def press( button: str , _action: str , done: list[ str ] = done , link: Link = link , plays: str = plays ) -> None:
				done.append( button )
				if done.count( "select" ) == 2 and plays:
					link.state.update( app={ "id": tcm.APP } , playing={ "state": "playing" , "title": plays } )

			connection = SimpleNamespace( press=press , launch=mock.AsyncMock( side_effect=done.append ) , close_front=mock.AsyncMock( side_effect=lambda done=done: done.append( "close" ) ) )
			link.hub = SimpleNamespace( connection=lambda _id , connection=connection: connection )  # type: ignore[assignment]
			with mock.patch.object( tcm , "fetch" , return_value=rows ) , mock.patch.object( tcm , "PLAY_SECONDS" , 0 ) , mock.patch( "app.devices.tcm.asyncio.sleep" , mock.AsyncMock() ):
				if error:
					with self.assertRaisesRegex( NotSupportedError , error ):
						await link.launch( "https://www.tcm.com/watchtcm/titles/8" , [] )
				else:
					await link.launch( "https://www.tcm.com/watchtcm/titles/8" , [] )
			self.assertEqual( done , [ tcm.APP , "close" , tcm.APP , "down" , "down" , "right" , "down" , "right" , "right" , "right" , "select" , "select" ] )
			self.assertFalse( link._walking )
		with mock.patch.object( tcm , "fetch" , return_value=rows ) , self.assertRaisesRegex( NotSupportedError , "right now" ):
			await link.launch( "https://www.tcm.com/watchtcm/titles/77" , [] )

	def test_what_is_a_spotify_link( self ) -> None:
		spotify_id = "2lIZef4lzdvZkiiCzvPKj7"
		for link , kind in (
			( f"https://open.spotify.com/album/{spotify_id}?si=x" , "album" ) , ( f"https://open.spotify.com/intl-de/track/{spotify_id}" , "track" ) ,
			( f"https://open.spotify.com/user/someone/playlist/{spotify_id}" , "playlist" ) , ( f"spotify:artist:{spotify_id}" , "artist" ) , ( f"spotify://show/{spotify_id}" , "show" ) ,
		):
			self.assertEqual( spotify.item( link ) , ( kind , spotify_id ) , link )
		for link in ( "https://open.spotify.com/search" , "spotify:track:1" , "com.spotify.client" , f"https://notspotify.com/album/{spotify_id}" , f"https://open.spotify.com/album/{spotify_id}x" ):
			self.assertIsNone( spotify.item( link ) , link )

	def test_what_spotify_is_searched_for( self ) -> None:
		pages = [ '{"title": "BRAT"}' , '<meta property="og:description" content="Charli xcx · Album · 2024"/>' ]
		with mock.patch.object( page , "read" , side_effect=pages ):
			self.assertEqual( spotify.look_up( "album" , "x" ) , "BRAT Charli xcx" )
		with mock.patch.object( page , "read" , side_effect=[ '{"title": "Today"}' ] ):
			self.assertEqual( spotify.look_up( "playlist" , "x" ) , "Today" )
		with mock.patch.object( page , "read" , side_effect=OSError ) , self.assertRaises( DeviceError ):
			spotify.look_up( "album" , "x" )

	async def test_a_spotify_link_is_searched_for( self ) -> None:
		for opens in ( True , False ):
			done: list[ str ] = []
			link = Link.__new__( Link )
			link.record , link.state = { "id": "tv" } , { "power": True , "can": [] , "playing": None , "app": None , "typing": False }

			async def press( button: str , _action: str , done: list[ str ] = done , link: Link = link , opens: bool = opens ) -> None:
				done.append( button )
				if button == "select":
					link.state[ "typing" ] = opens and done.count( "select" ) == 1
					if done.count( "select" ) == 4:
						link.state.update( app={ "id": spotify.APP } , playing={ "state": "playing" , "title": "360" , "artist": "Charli xcx" } )

			connection = SimpleNamespace( press=press , launch=mock.AsyncMock( side_effect=done.append ) , write_text=mock.AsyncMock( side_effect=lambda text , _mode , done=done: done.append( "type " + text ) ) , text=mock.AsyncMock( return_value="BRAT Charli xcx" ) )
			link.hub = SimpleNamespace( connection=lambda _id , connection=connection: connection )  # type: ignore[assignment]
			with mock.patch.multiple( spotify , look_up=lambda *_item: "BRAT Charli xcx" , KEYBOARD_SECONDS=0 , RESULT_SECONDS=0 , PLAY_SECONDS=0.1 ) , mock.patch( "app.devices.spotify.asyncio.sleep" , mock.AsyncMock() ):
				if opens:
					await link.launch( "https://open.spotify.com/album/2lIZef4lzdvZkiiCzvPKj7" , [] )
					typed = done.index( "type BRAT Charli xcx" )
					self.assertEqual( done[ typed + 1: ] , [ "down" , *[ "left" ] * spotify.FILTERS , "right" , "select" , "down" , *[ "left" ] * 7 , "select" , "select" ] )
				else:
					with self.assertRaises( NotSupportedError ):
						await link.launch( "https://open.spotify.com/album/2lIZef4lzdvZkiiCzvPKj7" , [] )
					self.assertFalse( any( each.startswith( "type" ) for each in done ) )
			self.assertEqual( done[ :15 ] , [ spotify.APP , *[ "up" ] * 5 , *[ "right" ] * 6 , "left" , "left" , "select" ] )
			self.assertEqual( done.count( "menu" ) , 0 if opens else spotify.SEARCH_TRIES - 1 )
			self.assertFalse( link._walking )

	async def test_a_spotify_link_that_starts_nothing_says_so( self ) -> None:
		link = Link.__new__( Link )
		link.record = { "id": "tv" }
		link.state = { "power": True , "can": [] , "app": { "id": spotify.APP } , "playing": { "state": "playing" , "title": "Old" , "artist": "Same" } , "typing": True }
		connection = SimpleNamespace( press=mock.AsyncMock() , launch=mock.AsyncMock() , write_text=mock.AsyncMock() , text=mock.AsyncMock( return_value="x" ) )
		link.hub = SimpleNamespace( connection=lambda _id: connection )  # type: ignore[assignment]
		with mock.patch.multiple( spotify , look_up=lambda *_item: "x" , RESULT_SECONDS=0 , PLAY_SECONDS=0 ) , mock.patch( "app.devices.spotify.asyncio.sleep" , mock.AsyncMock() ) , self.assertRaises( NotSupportedError ):
			await link.launch( "https://open.spotify.com/playlist/2lIZef4lzdvZkiiCzvPKj7" , [] )

	async def test_shuffle_waits_for_the_new_list( self ) -> None:
		done: list[ object ] = []
		connection = SimpleNamespace( set_shuffle=mock.AsyncMock( side_effect=done.append ) , press=mock.AsyncMock( side_effect=lambda *pressed: done.append( pressed ) ) )
		link = Link.__new__( Link )
		link.record , link.state = { "id": "tv" } , { "can": [ "shuffle" ] , "playing": { "state": "playing" , "title": "Old" , "shuffle": False } }
		link.hub = SimpleNamespace( connection=lambda _id: connection )  # type: ignore[assignment]
		waits = 0

		async def sleep( _seconds: float ) -> None:
			nonlocal waits
			waits += 1
			if waits == 3:
				self.assertEqual( done , [] )
				link.state[ "playing" ] = { "state": "playing" , "title": "New" , "shuffle": False }

		with mock.patch( "app.devices.hub.asyncio.sleep" , sleep ):
			await link._shuffle_when_started( link._playing_from() )
		self.assertEqual( done , [ True , ( "next" , "tap" ) ] )


class CollectionTest( unittest.TestCase ):
	def archive( self , values: dict[ str , object ] ) -> bytes:
		objects: list[ object ] = [ "$null" , {} ]
		keys , kept = [] , []
		for key , value in values.items():
			keys.append( plistlib.UID( len( objects ) ) )
			kept.append( plistlib.UID( len( objects ) + 1 ) )
			objects += [ key , value ]
		objects[ 1 ] = { "NS.keys": keys , "NS.objects": kept }
		return plistlib.dumps( { "$top": { "root": plistlib.UID( 1 ) } , "$objects": objects } , fmt=plistlib.FMT_BINARY )

	def test_the_playlist_and_the_place_in_it( self ) -> None:
		source = self.archive( { collection.TYPE: collection.TYPE_PREFIX + "Playlist" , collection.TITLE: "Summer" } )
		place = self.archive( { collection.TOTAL: 134 , collection.INDEX: 0 } )
		read = collection.read( SimpleNamespace( collectionInfoData=source , nowPlayingInfoData=place ) )
		self.assertEqual( read , { "collection": "Summer" , "collection_kind": "playlist" , "queue_index": 0 , "queue_total": 134 } )
		for nothing in ( None , SimpleNamespace( collectionInfoData=b"" , nowPlayingInfoData=b"" ) , SimpleNamespace( collectionInfoData=b"junk" , nowPlayingInfoData=b"junk" ) ):
			self.assertEqual( collection.read( nothing ) , collection.NOTHING )


class CaptionsTest( unittest.IsolatedAsyncioTestCase ):
	def connection( self , answer: dict ) -> tuple[ AppleConnection , mock.AsyncMock ]:
		sent = mock.AsyncMock( return_value=answer )
		found = AppleConnection.__new__( AppleConnection )
		found._caption = None
		found._queue = mock.AsyncMock( return_value=[] )
		found.atv = SimpleNamespace( apps=SimpleNamespace( main_instance=SimpleNamespace( api=SimpleNamespace( mediacontrol_command=sent ) ) ) )
		return found , sent

	async def test_what_the_tv_says_and_is_sent( self ) -> None:
		for setting , number in ( ( "auto" , 1 ) , ( "on" , 2 ) , ( "off" , 3 ) ):
			with self.subTest( setting ):
				connection , sent = self.connection( { "_c": { "_mcs": number } } )
				self.assertEqual( await connection.captions() , setting )
				self.assertEqual( sent.await_args.args[ 0 ].value , 12 )
				await connection.set_captions( setting )
				self.assertEqual( sent.await_args.args[ 0 ].value , 13 )
				self.assertEqual( sent.await_args.args[ 1 ] , { "_mcs": number } )

	async def test_what_plays_follows( self ) -> None:
		def track( name: str , tag: str = "" , *about: str ) -> protobuf.LanguageOption:
			return protobuf.LanguageOption( type=1 , languageTag=tag , displayName=name , characteristics=about )

		enable , disable = protobuf.CommandInfo_pb2.EnableLanguageOption , protobuf.CommandInfo_pb2.DisableLanguageOption
		sound = protobuf.LanguageOption( type=0 , languageTag="en" )
		plain , spoken , forced = track( "English" , "en-US" ) , track( "CC" , "" , caption_track.SPOKEN ) , track( "Forced" , "en" , caption_track.FORCED )
		spanish , was = track( "CC" , "es" , caption_track.SPOKEN ) , track( "English" , "eng" )
		for setting , offered , on , before , refused , sent in (
			( "on" , [ forced , spanish , plain , spoken ] , None , None , () , [ ( enable , spoken ) ] ) ,
			( "on" , [ forced , spanish , plain ] , None , None , () , [ ( enable , plain ) ] ) ,
			( "on" , [ forced ] , None , None , () , [] ) ,
			( "on" , [ spoken ] , was , None , () , [] ) ,
			( "on" , [ spoken ] , None , was , ( "CC" , ) , [ ( enable , spoken ) , ( enable , was ) ] ) ,
			( "off" , [ spoken ] , was , None , () , [ ( disable , was ) ] ) ,
			( "off" , [ spoken ] , caption_track.automatic() , None , () , [] ) ,
			( "auto" , [ spoken ] , was , None , ( "" , ) , [ ( enable , caption_track.automatic() ) ] ) ,
		):
			with self.subTest( setting=setting , on=on , before=before ):
				connection , _sent = self.connection( {} )
				item = protobuf.ContentItem( currentLanguageOptions=[ sound ] + ( [ on ] if on else [] ) )
				item.availableLanguageOptions.add( languageOptions=offered )
				connection._queue.return_value = [ item ]
				connection._caption = before
				connection._send_caption = mock.AsyncMock( side_effect=lambda _command , wanted: wanted.displayName not in refused )
				await connection.set_captions( setting )
				self.assertEqual( [ each.args for each in connection._send_caption.await_args_list ] , sent )
				connection._send_caption.side_effect = None
				connection._send_caption.return_value = False
				if sent and setting != "auto":
					with self.assertRaises( DeviceError ):
						await connection.set_captions( setting )

	def test_the_archive_apple_reads( self ) -> None:
		track = protobuf.LanguageOption( type=1 , characteristics=[ "a.b" ] , displayName="CC" , identifier="--CC" )
		made = plistlib.loads( caption_track.archive( track ) )
		objects = made[ "$objects" ]
		root = objects[ made[ "$top" ][ "root" ].data ]
		self.assertEqual( objects[ root[ "$class" ].data ][ "$classname" ] , "MRLanguageOption" )
		self.assertEqual( ( root[ "kMRLanguageOptionType" ] , objects[ root[ "kMRLanguageOptionDisplayName" ].data ] , objects[ root[ "kMRLanguageOptionLanguageTag" ].data ] ) , ( 1 , "CC" , "$null" ) )
		self.assertEqual( [ objects[ each.data ] for each in objects[ root[ "KMRLanguageOptionCharacteristics" ].data ][ "NS.objects" ] ] , [ "a.b" ] )
		# The bytes Apple's own code writes for the same track.
		self.assertEqual( objects[ objects[ root[ "protobuf" ].data ][ "data" ].data ][ "NS.data" ].hex() , "08011a03612e62220243432a042d2d4343" )

	async def test_an_answer_without_the_setting( self ) -> None:
		for answer in ( {} , { "_c": {} } , { "_c": { "_mcs": 0 } } ):
			with self.subTest( answer ) , self.assertRaises( DeviceError ):
				await self.connection( answer )[ 0 ].captions()

	async def test_without_the_companion_pairing( self ) -> None:
		connection = AppleConnection.__new__( AppleConnection )
		connection.atv = SimpleNamespace()
		with self.assertRaises( NotSupportedError ):
			await connection.captions()


class ReduceLoudSoundsTest( unittest.IsolatedAsyncioTestCase ):
	async def test_the_other_one_goes_first( self ) -> None:
		for on in ( True , False ):
			with self.subTest( on ) , mock.patch( "app.devices.apple.LOUD_SOUNDS_SECONDS" , 0 ):
				sent = mock.AsyncMock( return_value={ "_c": {} } )
				connection = AppleConnection.__new__( AppleConnection )
				connection.atv = SimpleNamespace( apps=SimpleNamespace( main_instance=SimpleNamespace( api=SimpleNamespace( _send_command=sent ) ) ) )
				await connection.set_reduce_loud_sounds( on )
				self.assertEqual( [ each.args for each in sent.await_args_list ] , [ ( "ToggleReduceLoudSounds" , { "ReduceLoundSoundsEnabled": value } ) for value in ( not on , on ) ] )

	async def test_without_the_companion_pairing( self ) -> None:
		connection = AppleConnection.__new__( AppleConnection )
		connection.atv = SimpleNamespace()
		with self.assertRaises( NotSupportedError ):
			await connection.set_reduce_loud_sounds( True )


class NoiseControlTest( unittest.IsolatedAsyncioTestCase ):
	PODS , TV , SPEAKER = "34:0E:22:00:00:01" , "0B49DB8C-0000-4000-8000-000000000000" , "A06E1C6A-0000-4000-8000-000000000000"

	def connection( self , outputs: list[ str ] , refusal: str = "" ) -> tuple[ AppleConnection , mock.AsyncMock ]:
		sent = mock.AsyncMock( return_value=protobuf.ProtocolMessage( errorDescription=refusal ) )
		found = AppleConnection.__new__( AppleConnection )
		found.state = lambda: { "outputs": [ { "id": each , "name": "" } for each in outputs ] }
		found._players = lambda: SimpleNamespace( protocol=SimpleNamespace( send_and_receive=sent ) )
		return found , sent

	async def test_what_is_sent( self ) -> None:
		connection , sent = self.connection( [ self.TV , self.PODS , self.SPEAKER ] )
		for mode , name in noise_control.MODES.items():
			with self.subTest( mode ):
				sent.reset_mock()
				await connection.set_noise_control( mode )
				text = b"AVOutputDeviceBluetoothListeningMode" + name.encode()
				inner = b"\x0a" + bytes( [ len( text ) ] ) + text + b"\x12\x11" + self.PODS.encode()
				# Type 110, and field 92, as Apple's own code writes them.
				self.assertIn( b"\xe2\x05" + bytes( [ len( inner ) ] ) + inner , sent.await_args.args[ 0 ].SerializeToString() )
				self.assertIn( b"\x08\x6e" , sent.await_args.args[ 0 ].SerializeToString() )
				self.assertEqual( sent.await_count , 1 )

	async def test_without_airpods_and_refused( self ) -> None:
		connection , sent = self.connection( [ self.TV , self.SPEAKER ] )
		with self.assertRaises( NotSupportedError ):
			await connection.set_noise_control( "off" )
		sent.assert_not_awaited()
		with self.assertRaisesRegex( DeviceError , "not now" ):
			await self.connection( [ self.PODS ] , "not now" )[ 0 ].set_noise_control( "off" )


class HeadphonesTest( unittest.IsolatedAsyncioTestCase ):
	PODS = "34:0E:22:00:00:01"

	def setUp( self ) -> None:
		for name , seconds in ( ( "RETURN_SECONDS" , 0 ) , ( "WAKE_SECONDS" , 0 ) ):
			patched = mock.patch.object( rules , name , seconds )
			patched.start()
			self.addCleanup( patched.stop )
		patched = mock.patch( "app.devices.hub.CONNECT_SECONDS" , 0.05 )
		patched.start()
		self.addCleanup( patched.stop )
		self.heard: list[ str ] = []
		self.asked: list[ list[ str ] ] = []
		self.refuses = False
		self.hub = hub = mock.Mock()
		hub.spawn = lambda work: asyncio.get_running_loop().create_task( work )
		hub.rules.heard = lambda event: self.heard.append( event.kind )
		hub.discovery.found , hub.discovery.listed , hub.discovery.speaker = {} , list , lambda *_any: False
		hub.discovery.current.return_value , hub.discovery.name_of.return_value = None , ""
		hub.headphones = rules.Headphones( hub )
		hub.links = {}
		hub.connection = lambda key: hub.links[ key ].connection
		self.tv , self.den = self.link( "tv" ) , self.link( "den" )

	def link( self , key: str ) -> Link:
		link = Link.__new__( Link )
		link.hub , link.record , link._expected , link._quiet_until = self.hub , { "id": key , "name": key , "kind": "apple_tv" , "identifier": key , "group_id": "" } , {} , 0.0
		link.recorder , link._settling , link._settled = mock.Mock() , None , "idle"
		link.state = { "power": True , "can": [ "speakers" ] , "playing": None , "app": None , "outputs": [ { "id": key , "name": key } ] }

		async def set_outputs( ids: list[ str ] ) -> None:
			self.asked.append( [ key , *ids ] )
			if not self.refuses:
				self.put( link , self.PODS in ids )

		link.connection = mock.Mock( set_outputs=set_outputs )
		self.hub.links[ key ] = link
		return link

	def put( self , link: Link , on: bool ) -> None:
		link._heard( { "outputs": link.state[ "outputs" ][ :1 ] + ( [ { "id": self.PODS , "name": "Pods" } ] if on else [] ) } )

	def settings( self , ** wanted: object ) -> None:
		self.hub.headphones.known = { self.PODS: { ** headphones.SETTINGS , "name": "Pods" , "address": self.PODS , "device_id": "tv" , ** wanted } }

	async def settle( self ) -> None:
		await asyncio.sleep( 0.02 )

	async def test_connected_by_address( self ) -> None:
		with self.assertRaises( NotSupportedError ):
			await self.tv.set_speakers( [ self.PODS , "self" ] )
		self.settings()
		await self.tv.set_speakers( [ self.PODS.lower() ] )
		self.assertEqual( self.asked , [ [ "tv" , self.PODS ] ] )
		self.assertEqual( [ ( each[ "id" ] , each[ "on" ] ) for each in self.tv.speakers() ] , [ ( "self" , False ) , ( self.PODS , True ) ] )
		self.refuses = True
		with self.assertRaisesRegex( DeviceError , "did not connect" ):
			await self.den.set_speakers( [ self.PODS ] )

	async def test_an_ipad_that_takes_them_back( self ) -> None:
		self.settings( bring_back=True )
		self.put( self.tv , True )
		for _round in range( 6 ):
			self.put( self.tv , False )
			await self.settle()
		# Heard three times, two of them fetched, and then left alone.
		self.assertEqual( len( self.asked ) , 2 )
		self.assertTrue( self.hub.headphones.held( self.PODS ) )
		self.assertEqual( self.heard.count( automations.HEADPHONES_ON ) , 3 )
		with self.assertRaises( DeviceError ):
			await self.tv.set_speakers( [ self.PODS ] , by_hand=False )
		# A person's press still works, and starts the count again.
		await self.tv.set_speakers( [ self.PODS ] )
		self.assertFalse( self.hub.headphones.held( self.PODS ) )
		self.put( self.tv , False )
		await self.settle()
		self.assertEqual( len( self.asked ) , 4 )

	async def test_ones_that_do_not_come_are_not_asked_for_ever( self ) -> None:
		self.settings( on_play=True )
		self.refuses = True
		for _round in range( 6 ):
			self.hub.headphones.heard( self.tv , automations.STARTED )
			await asyncio.sleep( 0.2 )
		self.assertEqual( len( self.asked ) , 3 )

	async def test_what_a_person_chose_stays( self ) -> None:
		self.settings( bring_back=True , on_play=True , on_power=True )
		self.put( self.tv , True )
		await self.tv.set_speakers( [ "self" ] ) if self.tv.speakers()[ 0 ][ "outputs" ] else self.hub.headphones.chosen( self.tv , "" , [ self.PODS ] )
		self.put( self.tv , False )
		self.hub.headphones.heard( self.tv , automations.STARTED )
		await self.settle()
		self.assertEqual( self.asked , [] )
		self.hub.headphones.heard( self.tv , automations.POWER_ON )
		await self.settle()
		self.assertEqual( self.asked , [ [ "tv" , self.PODS ] ] )
		# On to another TV by hand: the first does not want them back.
		await self.den.set_speakers( [ self.PODS ] )
		self.put( self.tv , False )
		await self.settle()
		self.assertEqual( len( self.asked ) , 2 )

	async def test_switched_off( self ) -> None:
		self.settings( enabled=False , bring_back=True , on_play=True , on_power=True , automations=False )
		self.put( self.tv , True )
		self.put( self.tv , False )
		for kind in ( automations.STARTED , automations.POWER_ON ):
			self.hub.headphones.heard( self.tv , kind )
		await self.settle()
		self.assertEqual( ( self.asked , self.heard ) , ( [] , [] ) )
		with self.assertRaises( DeviceError ):
			await self.tv.set_speakers( [ self.PODS ] , by_hand=False )
		await self.tv.set_speakers( [ self.PODS ] )
		self.assertEqual( len( self.asked ) , 1 )

	async def test_another_tv_or_one_asleep_is_left_alone( self ) -> None:
		self.settings( on_play=True )
		self.put( self.den , True )
		self.hub.headphones.heard( self.tv , automations.STARTED )
		self.hub.headphones.heard( self.den , automations.STARTED )
		await self.settle()
		self.put( self.den , False )
		self.tv.state[ "power" ] = False
		self.hub.headphones.heard( self.tv , automations.STARTED )
		await self.settle()
		self.assertEqual( self.asked , [] )


class MuteTest( unittest.IsolatedAsyncioTestCase ):
	def connection( self , kind: str ) -> tuple[ AppleConnection , mock.AsyncMock ]:
		sent = mock.AsyncMock()
		found = AppleConnection.__new__( AppleConnection )
		found.target = SimpleNamespace( kind=kind )
		found._players = lambda: SimpleNamespace( protocol=SimpleNamespace( send=sent ) )
		return found , sent

	async def test_the_key_goes_down_and_up( self ) -> None:
		connection , sent = self.connection( "apple_tv" )
		await connection.press( "mute" , "tap" )
		keys = [ protobuf.extract_inner( each.args[ 0 ] ).hidEventData for each in sent.await_args_list ]
		self.assertEqual( len( keys ) , 2 )
		self.assertIn( bytes.fromhex( "000c00e20001" ) , keys[ 0 ] )
		self.assertIn( bytes.fromhex( "000c00e20000" ) , keys[ 1 ] )

	async def test_not_held_and_not_on_a_homepod( self ) -> None:
		for kind , action in ( ( "apple_tv" , "hold" ) , ( "homepod" , "tap" ) ):
			connection , sent = self.connection( kind )
			with self.subTest( kind ) , self.assertRaises( NotSupportedError ):
				await connection.press( "mute" , action )
			sent.assert_not_awaited()


class CloseAllTest( unittest.IsolatedAsyncioTestCase ):
	"""A TV that acts as Family Room did, on tvOS 27.3."""
	def connection( self , apps: list[ str ] , front: str = HOME_APP , stuck: bool = False ) -> tuple[ AppleConnection , list[ str ] ]:
		did: list[ str ] = []
		heard: list[ Any ] = []
		# The newest first, and the card that is picked: -1 is Home.
		now = SimpleNamespace( apps=list( apps ) , front=front , card=-1 )

		async def say( name: str ) -> None:
			if name != now.front:
				now.front = name
				for call in heard:
					await call( { "TopShelfItemsKey": plistlib.dumps( { "$objects": [ "$null" , { "a": 1 } , name , "other" ] } , fmt=plistlib.FMT_BINARY ) } )

		async def press( button: str , action: str ) -> None:
			did.append( f"{button} {action}" )
			if ( button , action ) == ( "home" , "double" ):
				now.card = -1 if now.front == HOME_APP else now.apps.index( now.front )
			elif button == "left" and now.apps:
				now.card = 0
			elif button == "home":
				await say( HOME_APP )
			elif button == "select":
				await say( HOME_APP if now.card < 0 else now.apps[ now.card ] )

		async def swipe( *_where: int ) -> None:
			did.append( "swipe" )
			if now.card >= 0 and not stuck:
				now.apps.pop( now.card )
				now.card = min( now.card , len( now.apps ) - 1 )

		found = AppleConnection.__new__( AppleConnection )
		found.target = SimpleNamespace( kind="apple_tv" )
		found._front , found._fronted , found._closing = "" , None , asyncio.Lock()
		found.heard = lambda: None
		api = SimpleNamespace( listen_to=lambda _name , call: heard.append( call ) )
		found.atv = SimpleNamespace( apps=SimpleNamespace( main_instance=SimpleNamespace( api=api ) ) , touch=SimpleNamespace( swipe=swipe ) )
		found.press = press
		self.now = now
		return found , did

	async def asyncSetUp( self ) -> None:
		async def soon( work: Any , _seconds: float ) -> Any:
			return await asyncio.get_running_loop().create_task( REAL_WAIT( work , 0.01 ) )
		for what , other in ( ( "app.devices.apple.asyncio.sleep" , mock.AsyncMock() ) , ( "app.devices.apple.asyncio.wait_for" , soon ) ):
			patch = mock.patch( what , other )
			patch.start()
			self.addCleanup( patch.stop )

	async def test_it_stops_by_itself_when_none_is_left( self ) -> None:
		for count , swipes in ( ( 0 , 3 ) , ( 1 , 3 ) , ( 3 , 3 ) , ( 4 , 6 ) , ( 10 , 12 ) ):
			for from_app in ( False , True ):
				apps = [ f"app.{number}" for number in range( count ) ]
				with self.subTest( count=count , from_app=from_app ):
					connection , did = self.connection( apps , apps[ 0 ] if from_app and apps else HOME_APP )
					await connection.close_all()
					self.assertEqual( self.now.apps , [] )
					self.assertEqual( did.count( "swipe" ) , swipes )

	async def test_it_says_so_when_they_do_not_close( self ) -> None:
		connection , _did = self.connection( [ "app.0" ] , stuck=True )
		with self.assertRaisesRegex( DeviceError , "still open" ):
			await connection.close_all()

	def test_the_app_in_front( self ) -> None:
		for data in ( {} , { "TopShelfItemsKey": None } , { "TopShelfItemsKey": b"no" } , { "TopShelfItemsKey": plistlib.dumps( { "$objects": [ "$null" , { } ] } , fmt=plistlib.FMT_BINARY ) } ):
			self.assertEqual( front_app( data ) , "" )


class SiriTest( unittest.IsolatedAsyncioTestCase ):
	def setUp( self ) -> None:
		for name , value in ( ( "SIRI_KEYBOARD_SECONDS" , 0.01 ) , ( "SIRI_TYPE_SECONDS" , 0 ) , ( "SIRI_SENT_SECONDS" , 0.01 ) ):
			patch = mock.patch( f"app.devices.apple.{name}" , value )
			patch.start()
			self.addCleanup( patch.stop )

	def connection( self , says: list[ int ] , kind: str = "apple_tv" , types: bool = False ) -> tuple[ AppleConnection , list[ Any ] ]:
		"""A TV that answers its microphone button with these recording states,
		and with a keyboard when Type to Siri is on."""
		sent: list[ Any ] = []
		heard: list[ Any ] = []

		async def send( message: Any ) -> None:
			sent.append( message )
			if message.type == protobuf.SEND_HID_EVENT_MESSAGE and len( self.keys( sent ) ) == 1:
				if types:
					keyboard.text_focus_state = KeyboardFocusState.Focused
				for state in says:
					heard[ 0 ]( protobuf.ProtocolMessage.FromString( bytes( [ 8 , 30 , 0x9A , 2 , 2 , 8 , state ] ) ) )

		found = AppleConnection.__new__( AppleConnection )
		found.target = SimpleNamespace( kind=kind )
		keyboard = SimpleNamespace( text_focus_state=KeyboardFocusState.Unfocused )
		found.atv = SimpleNamespace( keyboard=keyboard )
		found._recording , found._siri = None , asyncio.Lock()
		answer = mock.AsyncMock( return_value=messages.create( protobuf.REGISTER_VOICE_INPUT_DEVICE_RESPONSE_MESSAGE ) )
		found._players = lambda: SimpleNamespace( protocol=SimpleNamespace( send=send , send_and_receive=answer , listen_to=lambda _type , call: heard.append( call ) ) )
		return found , sent

	def keys( self , sent: list[ Any ] ) -> list[ Any ]:
		return [ each for each in sent if each.type == protobuf.SEND_HID_EVENT_MESSAGE ]

	async def test_it_is_said_between_the_key_going_down_and_up( self ) -> None:
		connection , sent = self.connection( [ 1 ] )
		await connection.ask_siri( [ b"one" , b"two" ] )
		self.assertEqual( [ each.type for each in sent ] , [ protobuf.SEND_HID_EVENT_MESSAGE , protobuf.SEND_VOICE_INPUT_MESSAGE , protobuf.SEND_VOICE_INPUT_MESSAGE , protobuf.SEND_HID_EVENT_MESSAGE ] )
		blocks = [ protobuf.extract_inner( each ).dataBlock for each in sent[ 1:3 ] ]
		self.assertEqual( [ each.buffer.contents for each in blocks ] , [ b"one" , b"two" ] )
		self.assertEqual( [ each.time.timestamp for each in blocks ] , [ 0 , 320 ] )
		self.assertIn( bytes.fromhex( "000c00040001" ) , protobuf.extract_inner( sent[ 0 ] ).hidEventData )
		self.assertIn( bytes.fromhex( "000c00040000" ) , protobuf.extract_inner( sent[ 3 ] ).hidEventData )

	async def test_the_key_goes_up_when_it_does_not_listen( self ) -> None:
		with mock.patch( "app.devices.apple.SIRI_SECONDS" , 0.01 ):
			for says in ( [] , [ 2 ] ):
				connection , sent = self.connection( says )
				with self.subTest( says ) , self.assertRaisesRegex( DeviceError , "did not start listening" ):
					await connection.ask_siri( [ b"one" ] )
				self.assertEqual( [ each.type for each in sent ] , [ protobuf.SEND_HID_EVENT_MESSAGE ] * 2 )

	async def test_it_stops_when_the_tv_has_heard_enough( self ) -> None:
		connection , sent = self.connection( [ 1 , 2 ] )
		await connection.ask_siri( [ b"one" ] * 5 )
		self.assertEqual( len( sent ) , 2 )

	def typed( self , connection: AppleConnection , closes: bool = True ) -> list[ Any ]:
		"""What is done to a TV with its keyboard open."""
		did: list[ Any ] = []

		async def press( button: str , _action: str ) -> None:
			did.append( button )
			if button == "select" and closes:
				connection.atv.keyboard.text_focus_state = KeyboardFocusState.Unfocused

		async def write( text: str , mode: str ) -> None:
			did.append( ( text , mode ) )

		connection.press , connection.write_text = press , write
		return did

	async def test_it_is_typed_when_siri_opens_a_keyboard( self ) -> None:
		for says in ( [] , [ 1 , 2 ] ):
			with self.subTest( says ) , mock.patch( "app.devices.apple.SIRI_SECONDS" , 0.01 ):
				connection , sent = self.connection( says , types=True )
				did = self.typed( connection )
				await connection.ask_siri( [ b"one" ] , "Open Photos" )
				self.assertEqual( did , [ ( "Open Photos" , "set" ) , "down" , "select" ] )
				# Nothing is spoken, and the key is let go.
				self.assertEqual( [ each.type for each in sent ] , [ protobuf.SEND_HID_EVENT_MESSAGE ] * 2 )

	async def test_the_keyboard_of_siri_in_the_way( self ) -> None:
		connection , _sent = self.connection( [ 1 , 2 ] , types=True )
		did = self.typed( connection )
		with self.assertRaisesRegex( DeviceError , "type it instead" ):
			await connection.ask_siri( [ b"one" ] )
		self.assertEqual( did , [ "menu" ] )
		connection , _sent = self.connection( [ 1 , 2 ] , types=True )
		self.typed( connection , closes=False )
		with self.assertRaisesRegex( DeviceError , "did not close" ):
			await connection.ask_siri( [ b"one" ] , "Open Photos" )

	async def test_nothing_is_typed_into_another_keyboard( self ) -> None:
		connection , sent = self.connection( [ 1 ] )
		connection.atv.keyboard.text_focus_state = KeyboardFocusState.Focused
		did = self.typed( connection )
		with self.assertRaisesRegex( DeviceError , "close it first" ):
			await connection.ask_siri( [ b"one" ] , "Open Photos" )
		self.assertEqual( ( did , sent ) , ( [] , [] ) )
		# A recording is still said.
		await connection.ask_siri( [ b"one" ] )
		self.assertEqual( ( did , len( sent ) ) , ( [] , 3 ) )

	async def test_not_on_a_homepod( self ) -> None:
		connection , sent = self.connection( [ 1 ] , "homepod" )
		with self.assertRaises( NotSupportedError ):
			await connection.ask_siri( [ b"one" ] )
		self.assertEqual( sent , [] )

	def test_the_sound_of_the_words( self ) -> None:
		wav = b"RIFF\0\0\0\0WAVEfmt \x10\0\0\0\x01\0\x01\0" + ( 32000 ).to_bytes( 4 , "little" ) + b"\0" * 8 + b"data\0\xf0\xff\x7f" + b"\x10\0" * 32000
		with mock.patch( "app.devices.siri.subprocess.run" , return_value=SimpleNamespace( stdout=wav ) ) as run:
			samples = siri.speak( "-x hello" )
		self.assertNotIn( "-x hello" , run.call_args.args[ 0 ] )
		self.assertAlmostEqual( len( samples ) / 2 / siri.RATE , 1.9 , places=2 )
		self.assertEqual( samples[ 20000:20002 ] , b"\x10\0" )
		with mock.patch( "app.devices.siri.subprocess.run" , side_effect=FileNotFoundError ) , self.assertRaises( NotSupportedError ):
			siri.speak( "hello" )


class SiriStepTest( unittest.IsolatedAsyncioTestCase ):
	def setUp( self ) -> None:
		for name , value in ( ( "runner.SIRI_ANSWER_SECONDS" , 0 ) , ( "runner.GAP_SECONDS" , 0 ) , ( "runner.READY_SECONDS" , 0 ) , ( "siri.speak" , lambda text: text.encode() ) , ( "siri.encode" , lambda samples: [ samples ] ) ):
			patch = mock.patch( f"app.devices.{name}" , value )
			patch.start()
			self.addCleanup( patch.stop )
		self.connection = mock.AsyncMock()
		self.link = SimpleNamespace( id="tv" , name="Den" , connection=self.connection , state={ "can": [ "siri" ] } , expect=mock.Mock() )
		self.hub = SimpleNamespace( links={ "tv": self.link } , connection=lambda _id: self.connection )

	async def run_it( self ) -> str:
		return await runner.run( self.hub , "Music" , [ { "type": "siri" , "text": "Play Yesterday" } ] , "tv" )

	async def test_it_asks_and_expects_what_follows( self ) -> None:
		self.assertEqual( await self.run_it() , runner.OK )
		self.connection.ask_siri.assert_awaited_once_with( [ b"Play Yesterday" ] , "Play Yesterday" )
		self.assertIn( automations.STARTED , self.link.expect.call_args.args )

	async def test_what_went_wrong_is_told( self ) -> None:
		self.connection.ask_siri.side_effect = DeviceError( "not now" )
		self.assertEqual( await self.run_it() , "step 1: not now" )
		self.link.state = { "can": [] }
		self.assertTrue( ( await self.run_it() ).startswith( "step 1: " ) )
		self.connection.ask_siri.assert_awaited_once()


class LinkTest( unittest.TestCase ):
	def test_what_the_tv_is_handed( self ) -> None:
		for pasted , sent in (
			( "https://youtu.be/abc?si=x" , "youtube://www.youtube.com/watch?v=abc&si=x" ) ,
			( "youtube.com/watch?v=abc" , "youtube://www.youtube.com/watch?v=abc" ) ,
			( "https://www.youtube.com/shorts/abc" , "youtube://www.youtube.com/watch?v=abc" ) ,
			( "https://music.apple.com/us/album/x/1?i=2" , "https://music.apple.com/us/album/x/1?i=2" ) ,
			( "music.apple.com/us/album/x/1" , "https://music.apple.com/us/album/x/1" ) ,
			( "spotify:track:1" , "spotify:track:1" ) ,
			( "https://www.hulu.com/series/the-bear-05eb6a8e-90ed-4947-8c0b-e6536cbddd5f?x=1" , "hulu://series/05eb6a8e-90ed-4947-8c0b-e6536cbddd5f" ) ,
			( "hulu.com/watch/05eb6a8e-90ed-4947-8c0b-e6536cbddd5f" , "hulu://watch/05eb6a8e-90ed-4947-8c0b-e6536cbddd5f" ) ,
			( "https://www.hulu.com/hub/home" , "https://www.hulu.com/hub/home" ) ,
			( "https://tubitv.com/movies/100052519/the-beekeeper" , "https://tubitv.com/movies/100052519/the-beekeeper" ) ,
			( "https://www.peacocktv.com/watch-online/movies/the-bishops-wife/079d9e78-4a0a-393e-889c-e13a0ec5bfcd" , "https://www.peacocktv.com/deeplink?deeplinkData=%7B%22pvid%22%3A%22079d9e78-4a0a-393e-889c-e13a0ec5bfcd%22%2C%22type%22%3A%22PROGRAMME%22%2C%22action%22%3A%22PLAY%22%7D" ) ,
			( "https://www.peacocktv.com/watch/asset/tv/deadliest-lovers/6482595059418442112/seasons/1/episodes/the-18-year-secret-episode-1/ee793618-1bbd-34e0-857a-9e1b14a09858?x=1" , "https://www.peacocktv.com/deeplink?deeplinkData=%7B%22pvid%22%3A%22ee793618-1bbd-34e0-857a-9e1b14a09858%22%2C%22type%22%3A%22PROGRAMME%22%2C%22action%22%3A%22PLAY%22%7D" ) ,
			( "https://www.peacocktv.com/watch-online/tv/the-office/4902514835143843112" , "https://www.peacocktv.com/watch-online/tv/the-office/4902514835143843112" ) ,
			( "https://www.peacocktv.com/deeplink?deeplinkData=%7B%22pvid%22%3A%22079d9e78-4a0a-393e-889c-e13a0ec5bfcd%22%2C%22type%22%3A%22PROGRAMME%22%2C%22action%22%3A%22PLAY%22%7D" , "https://www.peacocktv.com/deeplink?deeplinkData=%7B%22pvid%22%3A%22079d9e78-4a0a-393e-889c-e13a0ec5bfcd%22%2C%22type%22%3A%22PROGRAMME%22%2C%22action%22%3A%22PLAY%22%7D" ) ,
			( "com.netflix.Netflix" , "com.netflix.Netflix" ) ,
		):
			with self.subTest( pasted ):
				self.assertEqual( tv_link( clean_app( pasted ) ) , sent )
		with self.assertRaises( HouseError ):
			clean_app( "two words" )


if __name__ == "__main__":
	unittest.main()
