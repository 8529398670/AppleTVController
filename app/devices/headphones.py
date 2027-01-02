"""Which headphones belong where, and connecting them without being asked.

Other devices want them too: an iPad takes AirPods back as soon as it plays
something, and two devices that each bring them back never stop. So whatever
happens by itself is counted, and after too many connections in a short time
the app keeps its hands off for a while. A person's press is never held back,
and starts the count again."""
from __future__ import annotations

import asyncio
import time
from datetime import datetime , timedelta
from typing import TYPE_CHECKING , Any

from app.core.db import BUCKET_HEADPHONES , Record , Store
from app.devices.driver import DeviceError
from app.models import automations , house , utc_now
from app.models import headphones as models

if TYPE_CHECKING:
	from app.devices.hub import Hub , Link

KIND_HEADPHONES = "headphones"
# This many connections (the headphones' own limit) within the first, and
# nothing happens by itself for the second.
COUNT_SECONDS = 5 * 60
HOLD_SECONDS = 10 * 60
# They may only be on their way from one ear to the other.
RETURN_SECONDS = 5.0
# A TV that was just switched on is not ready to take them.
WAKE_SECONDS = 4.0
CONNECT_SECONDS = 6.0


class Headphones:
	def __init__( self , hub: "Hub" ) -> None:
		self.hub = hub
		# By Bluetooth address.
		self.known: dict[ str , Record ] = {}
		self._counted: dict[ str , list[ float ] ] = {}
		self._held: dict[ str , float ] = {}
		# Sent away by a person, and so not brought back.
		self._parted: set[ str ] = set()
		self._learning: set[ str ] = set()
		self._fetching: set[ str ] = set()

	@staticmethod
	def read( store: Store ) -> dict[ str , Record ]:
		return { each[ "address" ]: each for each in house.listed( store , BUCKET_HEADPHONES ) }

	def where( self , address: str ) -> "Link | None":
		return next( ( link for link in self.hub.links.values() if link.connection is not None and address in link.worn() ) , None )

	# -- the brake ---------------------------------------------------------

	def held( self , address: str ) -> bool:
		return self._held.get( address , 0 ) > time.monotonic()

	def held_until( self , address: str ) -> datetime | None:
		left = self._held.get( address , 0 ) - time.monotonic()
		return utc_now() + timedelta( seconds=left ) if left > 0 else None

	def _count( self , address: str ) -> None:
		now = time.monotonic()
		counted = self._counted[ address ] = [ each for each in self._counted.get( address , [] ) if now - each < COUNT_SECONDS ] + [ now ]
		if len( counted ) >= self.known.get( address , models.SETTINGS )[ "limit" ] and not self.held( address ):
			self._held[ address ] = now + HOLD_SECONDS
			self.hub.log( "headphones held back" , { "headphones": self.known.get( address , {} ).get( "name" , address ) , "connections": len( counted ) } )
			self.hub.tell()

	def _home( self , link: "Link" , address: str ) -> bool:
		return self.known.get( address , models.SETTINGS )[ "device_id" ] in ( "" , link.id )

	def chosen( self , link: "Link" , wanted: str , left: list[ str ] ) -> None:
		"""A person connected wanted (or nothing) here, and sent left away."""
		self._parted.update( left )
		if wanted:
			self._counted.pop( wanted , None )
			self._held.pop( wanted , None )
			if self._home( link , wanted ):
				self._parted.discard( wanted )
			else:
				self._parted.add( wanted )

	def check( self , address: str ) -> None:
		"""Whether a step of a scene, a schedule or an automation may connect
		them."""
		if not self.known.get( address , models.SETTINGS )[ "enabled" ]:
			raise DeviceError( "the app may not connect those headphones by itself" )
		if self.held( address ):
			raise DeviceError( "those headphones keep being taken back, so they are left alone for a while" )

	def _log( self , message: str , link: "Link" , address: str , ** detail: Any ) -> None:
		self.hub.log( message , { "headphones": self.known.get( address , {} ).get( "name" , address ) , "device": link.name , ** detail } )

	# -- what it hears -----------------------------------------------------

	def learn( self , address: str , name: str ) -> None:
		known = self.known.get( address )
		if address not in self._learning and ( known is None or ( name and known[ "name" ] != " ".join( name.split() )[ :house.NAME_MAX ] ) ):
			self._learning.add( address )
			self.hub.spawn( self._learn( address , name ) )

	async def _learn( self , address: str , name: str ) -> None:
		try:
			self.known[ address ] = await self.hub.read( lambda store: models.remember( store , address , name ) )
			self.hub.tell()
		except house.HouseError:
			# The list is full.
			pass
		finally:
			self._learning.discard( address )

	def arrived( self , link: "Link" , address: str ) -> bool:
		"""Whether automations may hear of it."""
		quiet = self.held( address ) or not self.known.get( address , models.SETTINGS )[ "automations" ]
		self._log( "headphones connected" , link , address )
		self._count( address )
		if self._home( link , address ):
			self._parted.discard( address )
		return not quiet

	def left( self , link: "Link" , address: str ) -> bool:
		"""The same, for when they are gone."""
		self._log( "headphones left" , link , address )
		record = self.known.get( address , models.SETTINGS )
		if record[ "bring_back" ] and record[ "device_id" ] == link.id:
			self._fetch_soon( address , RETURN_SECONDS )
		return record[ "automations" ] and not self.held( address )

	def heard( self , link: "Link" , kind: str ) -> None:
		"""Something happened on a TV that may be the one they belong to."""
		for address , record in self.known.items():
			if record[ "device_id" ] != link.id:
				continue
			if kind == automations.POWER_ON and record[ "on_power" ]:
				self._parted.discard( address )
				self._fetch_soon( address , WAKE_SECONDS )
			elif kind == automations.STARTED and record[ "on_play" ]:
				self._fetch_soon( address , 0 )

	# -- connecting them by itself -----------------------------------------

	def _fetch_soon( self , address: str , wait: float ) -> None:
		if address not in self._fetching:
			self._fetching.add( address )
			self.hub.spawn( self._fetch( address , wait ) )

	def _may_fetch( self , address: str ) -> Any:
		record = self.known.get( address )
		link = self.hub.links.get( record[ "device_id" ] ) if record is not None and record[ "enabled" ] else None
		if link is None or link.connection is None or link.state[ "power" ] is False or "speakers" not in link.state[ "can" ]:
			return None
		return None if address in self._parted or self.held( address ) or self.where( address ) is not None else link

	async def _fetch( self , address: str , wait: float ) -> None:
		try:
			await asyncio.sleep( wait )
			link = self._may_fetch( address )
			if link is None:
				return
			try:
				await link.set_speakers( [ address ] , by_hand=False )
				result = "ok"
			except DeviceError as error:
				# One that worked is counted when it is heard.
				self._count( address )
				result = str( error )
			self._log( "headphones fetched by the app" , link , address , result=result )
		finally:
			self._fetching.discard( address )
