"""Hears devices announce themselves on the home network (multicast DNS).

It listens all the time rather than asking once: pyatv's own scan sends one
question from a port of its own, and behind a firewall that lets nothing in,
the answers to that never arrive. Listening on port 5353 like every other
mDNS program, answers that go to everyone do.

A device that says goodbye, or whose announcement expires, stays listed with
its last address: a sleeping Apple TV goes quiet, and its address is still the
best one to try.
"""
from __future__ import annotations

import asyncio
from typing import Callable

from zeroconf import IPVersion , ServiceStateChange
from zeroconf.asyncio import AsyncServiceBrowser , AsyncServiceInfo , AsyncZeroconf

from app.devices.driver import KIND_APPLE_TV , KIND_HOMEPOD , Found

AIRPLAY = "_airplay._tcp.local."
RESOLVE_MILLISECONDS = 3000
KINDS = { "AppleTV": KIND_APPLE_TV , "AudioAccessory": KIND_HOMEPOD }


def kind_of( model: str ) -> str:
	"""The kind a model name stands for, or "" for one this app has no use
	for (a Mac, a TV set, somebody's speaker)."""
	for prefix , kind in KINDS.items():
		if model.startswith( prefix ):
			return kind
	return ""


def read( name: str , address: str , properties: dict[ str , str | None ] ) -> Found | None:
	"""One AirPlay announcement as a Found, or None when it is not a device
	this app knows."""
	model = properties.get( "model" ) or ""
	identifier = ( properties.get( "deviceid" ) or "" ).upper()
	kind = kind_of( model )
	if not kind or not identifier or not address:
		return None
	# tsid is there only on the two halves of a stereo pair; gpn names it.
	group = properties.get( "tsid" ) or ""
	return Found(
		id=identifier ,
		name=name ,
		address=address ,
		model=model ,
		kind=kind ,
		group_id=group ,
		group_name=( properties.get( "gpn" ) or "" ) if group else "" ,
		leader=not group or properties.get( "igl" ) == "1" ,
		output_id=( properties.get( "psi" ) or "" ).upper() ,
		playing_with=properties.get( "gid" ) or "" ,
	)


class Discovery:
	def __init__( self , changed: Callable[ [ Found ] , None ] ) -> None:
		self.found: dict[ str , Found ] = {}
		self._services: dict[ str , str ] = {}
		self._changed = changed
		self._zeroconf: AsyncZeroconf | None = None
		self._browser: AsyncServiceBrowser | None = None
		self._tasks: set[ asyncio.Task[ None ] ] = set()

	async def start( self ) -> None:
		if self._zeroconf is not None:
			return
		self._zeroconf = AsyncZeroconf( ip_version=IPVersion.V4Only )
		self._browser = AsyncServiceBrowser( self._zeroconf.zeroconf , [ AIRPLAY ] , handlers=[ self._heard ] )

	async def stop( self ) -> None:
		for task in list( self._tasks ):
			task.cancel()
		if self._browser is not None:
			await self._browser.async_cancel()
		if self._zeroconf is not None:
			await self._zeroconf.async_close()
		self._browser = self._zeroconf = None

	def _heard( self , zeroconf: object , service_type: str , name: str , state_change: ServiceStateChange ) -> None:
		if state_change is ServiceStateChange.Removed:
			found = self.found.get( self._services.get( name , "" ) )
			if found is not None:
				found.present = False
			return
		task = asyncio.get_running_loop().create_task( self._resolve( name ) )
		self._tasks.add( task )
		task.add_done_callback( self._tasks.discard )

	async def _resolve( self , name: str ) -> None:
		if self._zeroconf is None:
			return
		info = AsyncServiceInfo( AIRPLAY , name )
		try:
			if not await info.async_request( self._zeroconf.zeroconf , RESOLVE_MILLISECONDS ):
				return
		except Exception as error:  # noqa: BLE001 -- one odd answer must not end the listening
			print( f"[devices] could not read an announcement: {type(error).__name__}" , flush=True )
			return
		addresses = info.parsed_addresses( IPVersion.V4Only )
		found = read( name.removesuffix( "." + AIRPLAY ) , addresses[ 0 ] if addresses else "" , info.decoded_properties )
		if found is None:
			return
		self._services[ name ] = found.id
		self.found[ found.id ] = found
		self._changed( found )

	# -- asking ------------------------------------------------------------

	def listed( self ) -> list[ Found ]:
		"""Every device once: a stereo pair is its leader, under the pair's
		name."""
		pairs: dict[ str , Found ] = {}
		rows = []
		for found in self.found.values():
			if not found.group_id:
				rows.append( found )
			elif found.group_id not in pairs or found.leader:
				pairs[ found.group_id ] = found
		return sorted( rows + list( pairs.values() ) , key=lambda each: ( each.kind , each.name.lower() ) )

	def current( self , identifier: str , group_id: str ) -> Found | None:
		"""Where a saved device is now: itself, or for a pair whichever half
		leads it today."""
		if group_id:
			halves = [ each for each in self.found.values() if each.group_id == group_id ]
			leader = next( ( each for each in halves if each.leader ) , None )
			if leader is not None or halves:
				return leader or halves[ 0 ]
		return self.found.get( identifier )

	def name_of( self , identifier: str ) -> str:
		found = self.found.get( identifier )
		return found.name if found is not None else ""

	def speaker( self , identifier: str , name: str ) -> bool:
		"""Whether an output is a device on the network (a HomePod, another
		Apple TV), and so not somebody's headphones."""
		return any( identifier.upper() in ( each.id , each.output_id ) or name in ( each.name , each.group_name ) for each in self.found.values() )
