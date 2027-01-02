"""Runs the schedules that are due. A background job (app/core/housekeeping.py)
calls run every 30 seconds, in a worker thread, so a schedule starts within half
a minute of its time."""
from __future__ import annotations

from contextlib import suppress
from typing import TYPE_CHECKING

from app.core import jobs
from app.core.db import BUCKET_SCHEDULES , Record
from app.devices import runner
from app.models import house , schedules , to_iso , utc_now

if TYPE_CHECKING:
	from app.devices.hub import Hub

JOB_NAME = "schedules"
TOPIC = "schedules"


async def fire( hub: "Hub" , record: Record ) -> None:
	steps = record[ "steps" ]
	link = hub.links.get( record.get( "device_id" ) or "" )
	if record[ "sleep" ] and link is not None and link.record.get( "soft_sleep" ):
		steps = [ { ** step , "soft": True } for step in steps ]
	result = await runner.run( hub , record[ "name" ] , steps , record.get( "device_id" ) or "" )
	if not record[ "sleep" ]:
		hub.later( lambda store: house.note( store , BUCKET_SCHEDULES , record[ "id" ] , { "last_at": to_iso( utc_now() ) , "last_result": result } ) )
	hub.later( lambda _store: hub.tell( TOPIC ) )
	hub.tell()
	hub.log( "schedule ran" , { "schedule": record[ "name" ] , "result": result } )


def run( hub: "Hub" ) -> jobs.Answer:
	loop , scope = hub.loop , hub.scope()
	if loop is None or not scope or not hub.settings.get().devices.enabled:
		return "off" , ""
	with hub.manager.borrow( scope ) as store:
		due , missed = schedules.take_due( store , utc_now() )
	for record in due:
		with suppress( RuntimeError ):
			loop.call_soon_threadsafe( lambda each=record: hub.spawn( fire( hub , each ) ) )
	for record in missed:
		hub.log( "schedule skipped" , { "schedule": record[ "name" ] , "was_due": record[ "next_at" ] } )
	if missed:
		hub.tell( TOPIC )
	return f"{len(due)} started, {len(missed)} missed" , ""
