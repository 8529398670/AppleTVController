"""Decides which automations an event sets off, and runs them."""
from __future__ import annotations

import time
from typing import TYPE_CHECKING

from app.core.db import BUCKET_AUTOMATIONS , Record
from app.devices import runner
from app.models import automations , house , to_iso , utc_now

if TYPE_CHECKING:
	from app.devices.hub import Event , Hub

TOPIC = "automations"


class Rules:
	def __init__( self , hub: "Hub" ) -> None:
		self.hub = hub
		# When each last ran, by this process's clock: the cooldown.
		self._ran: dict[ str , float ] = {}

	def heard( self , event: "Event" ) -> None:
		self.hub.spawn( self._match( event ) )

	async def _match( self , event: "Event" ) -> None:
		for record in await self.hub.read( lambda store: house.listed( store , BUCKET_AUTOMATIONS ) ):
			if not automations.applies( record , event.kind , event.device_id , event.app , event.at ):
				continue
			now = time.monotonic()
			last = self._ran.get( record[ "id" ] )
			if last is not None and now - last < record[ "cooldown_seconds" ]:
				continue
			self._ran[ record[ "id" ] ] = now
			self.hub.spawn( self.fire( record , event.device_id ) )

	async def fire( self , record: Record , device_id: str ) -> str:
		result = await runner.run( self.hub , record[ "name" ] , record[ "steps" ] , device_id or record[ "device_id" ] )
		ran = { "last_at": to_iso( utc_now() ) , "last_result": result }

		def write( each: Record ) -> None:
			each.update( ran , runs=each.get( "runs" , 0 ) + 1 )

		self.hub.later( lambda store: store.update_value( BUCKET_AUTOMATIONS , record[ "id" ] , write ) )
		self.hub.later( lambda _store: self.hub.tell( TOPIC ) )
		self.hub.log( "automation ran" , { "automation": record[ "name" ] , "result": result } )
		return result
