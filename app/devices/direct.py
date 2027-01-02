"""
Finding an Apple TV through Tailscale, where nothing it announces arrives.

pyatv asks a device what it offers with mDNS, which an Apple TV answers only on
its own network. Its AirPlay port answers anyone, with the same description it
announces. The Companion port is in no answer: it is looked for among the ports
it can be, once, and remembered while it stays the same.
"""

import asyncio
import ipaddress
import plistlib
from typing import Any

import aiohttp
import pyatv
from pyatv.core import mdns
from pyatv.core.scan import BaseScanner
from pyatv.interface import BaseConfig

from app.models.devices import TAILSCALE

AIRPLAY_PORT = 7000
INFO_SECONDS = 6
INFO_MAX = 65536
# Apple TVs take the Companion port from these.
COMPANION_PORTS = range( 49152 , 65536 )
OPEN_SECONDS = 2.0
ANSWER_SECONDS = 3.0
LOOK_SECONDS = 30
LOOK_AT_ONCE = 256
# A Companion frame that says nothing: its kind, and a length of 0.
NOTHING = b"\x01\x00\x00\x00"

_ports: dict[ str , int ] = {}


def is_tailscale( address: str ) -> bool:
	return ipaddress.IPv4Address( address ) in TAILSCALE


def read_txt( raw: bytes ) -> dict[ str , str ]:
	"""The entries of a DNS TXT record: each is its length, then key=value."""
	found , at = {} , 0
	while at < len( raw ):
		entry = raw[ at + 1:at + 1 + raw[ at ] ]
		at += 1 + raw[ at ]
		key , _equals , value = entry.decode( "utf-8" , "replace" ).partition( "=" )
		if key:
			found[ key ] = value
	return found


async def describe( address: str ) -> tuple[ str , dict[ str , str ] ] | None:
	"""The name and the AirPlay announcement of what answers there."""
	try:
		async with (
			aiohttp.ClientSession( timeout=aiohttp.ClientTimeout( total=INFO_SECONDS ) ) as session ,
			session.get( f"http://{address}:{AIRPLAY_PORT}/info" , headers={ "User-Agent": "AirPlay/550.10" } , allow_redirects=False ) as answer ,
		):
			body = bytearray()
			async for part in answer.content.iter_any():
				body += part
				if len( body ) > INFO_MAX:
					return None
		info = plistlib.loads( bytes( body ) )
		return str( info[ "name" ] ) , read_txt( info[ "txtAirPlay" ] )
	except ( aiohttp.ClientError , OSError , TimeoutError , ValueError , KeyError , TypeError , IndexError , plistlib.InvalidFileException ):
		return None


async def _is_companion( address: str , port: int ) -> bool:
	"""Whether the Companion service answers there: it greets with an empty
	frame, and nothing else on an Apple TV does."""
	writer = None
	try:
		reader , writer = await asyncio.wait_for( asyncio.open_connection( address , port ) , OPEN_SECONDS )
		writer.write( NOTHING )
		return await asyncio.wait_for( reader.readexactly( len( NOTHING ) ) , ANSWER_SECONDS ) == NOTHING
	except ( OSError , TimeoutError , asyncio.IncompleteReadError ):
		return False
	finally:
		if writer is not None:
			writer.close()


async def _look( address: str ) -> int:
	places = iter( COMPANION_PORTS )
	found: list[ int ] = []

	async def look() -> None:
		for port in places:
			if found:
				return
			if await _is_companion( address , port ):
				found.append( port )

	await asyncio.gather( *( look() for _each in range( LOOK_AT_ONCE ) ) )
	return found[ 0 ] if found else 0


async def companion_port( address: str ) -> int:
	"""0 when it was not found."""
	known = _ports.get( address , 0 )
	if known and await _is_companion( address , known ):
		return known
	try:
		port = await asyncio.wait_for( _look( address ) , LOOK_SECONDS )
	except TimeoutError:
		port = 0
	if port:
		_ports[ address ] = port
	return port


class _Scanner( BaseScanner ):
	"""pyatv's own reading of announcements, given these."""

	def __init__( self , services: list[ mdns.Service ] ) -> None:
		super().__init__()
		self.heard = services

	async def process( self , timeout: int ) -> None:
		self.handle_response( mdns.Response( self.heard , False , None ) )


async def find( address: str ) -> BaseConfig | None:
	"""What pyatv.scan gives on the home network."""
	described = await describe( address )
	if described is None:
		return None
	name , properties = described
	port = await companion_port( address )
	if not port:
		print( f"[devices] {name}: no Companion port answers at its Tailscale address" , flush=True )
		return None
	place = ipaddress.IPv4Address( address )
	model = properties.get( "model" , "" )
	companion = { "rpmd": model , "rpmrtid": properties.get( "psi" , "" ) , "rpfl": "0x367A2" }
	raop = { "am": model , "ft": properties.get( "features" , "" ) , "sf": properties.get( "flags" , "" ) , "pk": properties.get( "pk" , "" ) , "ov": properties.get( "osvers" , "" ) , "vs": properties.get( "srcvers" , "" ) , "cn": "0,1,2,3" , "et": "0,3,5" , "md": "0,1,2" , "tp": "UDP" }
	scanner = _Scanner( [
		mdns.Service( "_airplay._tcp.local" , name , place , AIRPLAY_PORT , properties ) ,
		mdns.Service( "_companion-link._tcp.local" , name , place , port , companion ) ,
		mdns.Service( "_raop._tcp.local" , f"{properties.get( 'deviceid' , '' ).replace( ':' , '' )}@{name}" , place , AIRPLAY_PORT , raop ) ,
	] )
	methods: Any
	for protocol , methods in pyatv.PROTOCOLS.items():
		scanner.add_service_info( protocol , methods.service_info )
		for kind , handler in methods.scan().items():
			scanner.add_service( kind , handler , methods.device_info )
	return ( await scanner.discover( 0 ) ).get( place )
