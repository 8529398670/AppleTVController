"""Every signed-in user may change everything about the house; a viewer
nothing. And what an Apple TV is handed for a pasted link."""
from __future__ import annotations

import unittest
from types import SimpleNamespace
from unittest import mock

from app.devices.apple import tv_link
from app.devices.hub import Link
from app.models import users
from app.models.devices import clean_app
from app.models.house import HouseError
from app.tests.route_support import RoutesTestCase

SCHEDULE = { "name": "Morning" , "time": "07:30" , "days": [ 0 , 2 ] , "zone": "UTC" , "enabled": False , "steps": [ { "type": "wait" , "seconds": 1 } ] }


class HouseAccessTest( RoutesTestCase ):
	def post( self , cookie: str , path: str , **body: object ) -> tuple[ int , dict ]:
		return self.call( "POST" , path , cookie=cookie , body={ "csrf_token": self.csrf( cookie ) , **body } )

	def test_a_user_keeps_schedules( self ) -> None:
		status , made = self.post( self.user_cookie , "/api/schedules" , **SCHEDULE )
		self.assertIn( status , ( 200 , 201 ) , made )
		self.assertEqual( self.post( self.user_cookie , f"/api/schedules/{made['id']}/delete" )[ 0 ] , 200 )
		self.assertEqual( self.post( self.user_cookie , f"/api/schedules/{made['id']}/restore" )[ 0 ] , 200 )

	def test_a_user_reaches_the_devices_and_a_viewer_changes_nothing( self ) -> None:
		viewer = self.session( users.create_user( self.store , "Vi" , users.ROLE_VIEWER ).id )
		self.assertEqual( self.call( "GET" , "/api/devices/found" , cookie=self.user_cookie )[ 0 ] , 200 )
		# No such device, rather than not allowed.
		self.assertEqual( self.post( self.user_cookie , "/api/devices/none/rename" , name="Den" )[ 0 ] , 404 )
		self.assertEqual( self.post( viewer , "/api/devices/none/rename" , name="Den" )[ 0 ] , 403 )
		self.assertEqual( self.post( viewer , "/api/schedules" , **SCHEDULE )[ 0 ] , 403 )

	def test_every_instance_shares_the_house( self ) -> None:
		_instance , store , canary = self.second_instance()
		member = self.session( users.create_user( store , "Mo" , users.ROLE_USER ).id , store )
		viewer = self.session( users.create_user( store , "Vi" , users.ROLE_VIEWER ).id , store )
		made = self.post( self.owner_cookie , "/api/schedules" , **SCHEDULE )[ 1 ]
		for cookie in ( member , viewer , self.control_cookie ):
			self.assertTrue( self.call( "GET" , "/api/me" , cookie=cookie )[ 1 ][ "devices_enabled" ] )
			for path in ( "devices" , "devices/found" , "scenes" , "automations" , "history" ):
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

	def test_signed_out_there_are_no_devices( self ) -> None:
		self.assertEqual( self.call( "GET" , "/api/devices" )[ 0 ] , 404 )


class WholeHouseTest( unittest.IsolatedAsyncioTestCase ):
	async def test_a_link_plays_on_every_homepod( self ) -> None:
		rows = [ { "id": "self" , "outputs": [ "TV" ] } , { "id": "pair" , "outputs": [ "L" , "R" ] } , { "id": "bath" , "outputs": [ "B" ] } , { "id": "gone" , "outputs": [] } ]
		done: list[ object ] = []
		connection = SimpleNamespace( set_outputs=mock.AsyncMock( side_effect=done.append ) , launch=mock.AsyncMock( side_effect=done.append ) )
		link = Link.__new__( Link )
		link.record , link.state = { "id": "tv" } , { "power": True , "can": [] }
		link.hub = SimpleNamespace( connection=lambda _id: connection )  # type: ignore[assignment]
		with mock.patch.object( Link , "speakers" , lambda _self: rows ):
			await link.launch( "x:y" , [ "homepods" ] )
			await link.launch( "x:y" , [] )
		self.assertEqual( done , [ [ "L" , "R" , "B" ] , "x:y" , "x:y" ] )


class LinkTest( unittest.TestCase ):
	def test_what_the_tv_is_handed( self ) -> None:
		for pasted , sent in (
			( "https://youtu.be/abc?si=x" , "youtube://www.youtube.com/watch?v=abc&si=x" ) ,
			( "youtube.com/watch?v=abc" , "youtube://www.youtube.com/watch?v=abc" ) ,
			( "https://www.youtube.com/shorts/abc" , "youtube://www.youtube.com/watch?v=abc" ) ,
			( "https://music.apple.com/us/album/x/1?i=2" , "https://music.apple.com/us/album/x/1?i=2" ) ,
			( "music.apple.com/us/album/x/1" , "https://music.apple.com/us/album/x/1" ) ,
			( "spotify:track:1" , "spotify:track:1" ) ,
			( "com.netflix.Netflix" , "com.netflix.Netflix" ) ,
		):
			with self.subTest( pasted ):
				self.assertEqual( tv_link( clean_app( pasted ) ) , sent )
		with self.assertRaises( HouseError ):
			clean_app( "two words" )


if __name__ == "__main__":
	unittest.main()
