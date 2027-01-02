"""An Apple TV found by its Tailscale address, where it announces nothing."""
import asyncio
import plistlib
import unittest
from typing import Any
from unittest import mock

from pyatv.const import Protocol

from app.devices import apple , direct
from app.models.devices import clean_address
from app.models.house import HouseError

ADDRESS = "100.100.1.2"
HELLO = direct.NOTHING
SAYS = {
	"deviceid": "AA:BB:CC:DD:EE:01" , "model": "AppleTV14,1" , "features": "0x4A7FDFD5,0x3C177FDE" , "flags": "0x18644" ,
	"osvers": "27.3" , "pi": "00000000-0000-0000-0000-000000000001" , "psi": "00000000-0000-0000-0000-000000000002" , "acl": "0" ,
}


def txt( entries: dict[ str , str ] ) -> bytes:
	rows = [ f"{key}={value}".encode() for key , value in entries.items() ]
	return b"".join( bytes( [ len( row ) ] ) + row for row in rows )


class DirectTest( unittest.IsolatedAsyncioTestCase ):
	def setUp( self ) -> None:
		direct._ports.clear()

	async def serve( self , answer: Any ) -> int:
		async def told( reader: asyncio.StreamReader , writer: asyncio.StreamWriter ) -> None:
			await answer( reader , writer )
			writer.close()

		server = await asyncio.start_server( told , "127.0.0.1" , 0 )
		self.addAsyncCleanup( server.wait_closed )
		self.addCleanup( server.close )
		return server.sockets[ 0 ].getsockname()[ 1 ]

	async def info( self , body: bytes ) -> Any:
		async def answer( reader: asyncio.StreamReader , writer: asyncio.StreamWriter ) -> None:
			await reader.readuntil( b"\r\n\r\n" )
			writer.write( b"HTTP/1.1 200 OK\r\nContent-Length: %d\r\n\r\n" % len( body ) + body )
			await writer.drain()

		with mock.patch.object( direct , "AIRPLAY_PORT" , await self.serve( answer ) ):
			return await direct.describe( "127.0.0.1" )

	async def test_it_reads_what_the_tv_says_of_itself( self ) -> None:
		self.assertEqual( await self.info( plistlib.dumps( { "name": "Den" , "txtAirPlay": txt( SAYS ) } , fmt=plistlib.FMT_BINARY ) ) , ( "Den" , SAYS ) )
		for body in ( b"" , b"<html>" , plistlib.dumps( [ 1 ] ) , plistlib.dumps( { "name": "Den" } ) , b"x" * ( direct.INFO_MAX + 1 ) ):
			self.assertIsNone( await self.info( body ) , body[ :20 ] )

	async def test_the_companion_port_is_the_one_that_greets( self ) -> None:
		async def greets( reader: asyncio.StreamReader , writer: asyncio.StreamWriter ) -> None:
			writer.write( HELLO )
			await writer.drain()

		async def other( reader: asyncio.StreamReader , writer: asyncio.StreamWriter ) -> None:
			writer.write( b"SSH-2.0" )
			await writer.drain()

		wrong , right = await self.serve( other ) , await self.serve( greets )
		with mock.patch.object( direct , "COMPANION_PORTS" , ( wrong , right ) ):
			self.assertEqual( await direct.companion_port( "127.0.0.1" ) , right )
		# Remembered, and looked for again only once it no longer answers.
		with mock.patch.object( direct , "COMPANION_PORTS" , () ):
			self.assertEqual( await direct.companion_port( "127.0.0.1" ) , right )
			direct._ports[ "127.0.0.1" ] = wrong
			self.assertEqual( await direct.companion_port( "127.0.0.1" ) , 0 )

	async def test_it_finds_what_a_scan_at_home_finds( self ) -> None:
		with mock.patch.object( direct , "describe" , mock.AsyncMock( return_value=( "Den" , SAYS ) ) ) , mock.patch.object( direct , "companion_port" , mock.AsyncMock( return_value=55000 ) ) as port:
			config = await apple.find( ADDRESS )
			found = await apple.AppleDriver().identify( ADDRESS )
			assert config is not None and found is not None
			self.assertEqual( ( str( config.address ) , config.name , config.identifier ) , ( ADDRESS , "Den" , SAYS[ "deviceid" ] ) )
			self.assertEqual( { each.protocol: each.port for each in config.services } , { Protocol.AirPlay: 7000 , Protocol.RAOP: 7000 , Protocol.Companion: 55000 } )
			self.assertEqual( ( found.id , found.name , found.kind , found.address ) , ( SAYS[ "deviceid" ] , "Den" , "apple_tv" , ADDRESS ) )
			port.return_value = 0
			self.assertIsNone( await apple.find( ADDRESS ) )

	def test_which_addresses_are_taken( self ) -> None:
		for good in ( "192.168.1.20" , "100.64.0.1" , "100.127.255.254" ):
			self.assertEqual( clean_address( good ) , good )
		for bad in ( "100.63.255.255" , "100.128.0.1" , "8.8.8.8" , "127.0.0.1" , "apple-tv" ):
			with self.assertRaises( HouseError , msg=bad ):
				clean_address( bad )
