"""Every signed-in user may change everything about the house; a viewer
nothing. And what an Apple TV is handed for a pasted link."""
from __future__ import annotations

import unittest
from unittest import mock

from app.devices.apple import tv_link
from app.models import users
from app.models.devices import clean_app
from app.models.house import HouseError
from app.routes import devices
from app.tests.route_support import RoutesTestCase

SCHEDULE = { "name": "Morning" , "time": "07:30" , "days": [ 0 , 2 ] , "zone": "UTC" , "enabled": False , "steps": [ { "type": "wait" , "seconds": 1 } ] }


class HouseAccessTest( RoutesTestCase ):
	def setUp( self ) -> None:
		super().setUp()
		self.enterContext( mock.patch.object( devices , "scope_from" , lambda request: devices.hub_of( request ).scope() ) )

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
