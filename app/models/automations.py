"""Automations: when this happens, and that is so, do these steps."""
from __future__ import annotations

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from app.core.db import BUCKET_AUTOMATIONS , BUCKET_DEVICES , Record , Store
from app.models import house , steps
from app.models.devices import clean_app
from app.models.house import HouseError
from app.models.schedules import clean_clock , clean_days , clean_zone

MAX_AUTOMATIONS = 100
MAX_COOLDOWN = 24 * 60 * 60

HEADPHONES_ON = "headphones_connected"
HEADPHONES_OFF = "headphones_disconnected"
STARTED = "playing_started"
PAUSED = "playing_paused"
STOPPED = "playing_stopped"
# Another app plays, and another is on the screen: the second is heard without
# anything playing.
APP_OPENED = "app_opened"
APP_FRONT = "app_in_front"
POWER_ON = "power_on"
POWER_OFF = "power_off"
TRIGGERS = ( HEADPHONES_ON , HEADPHONES_OFF , STARTED , PAUSED , STOPPED , APP_OPENED , APP_FRONT , POWER_ON , POWER_OFF )


def _fields( store: Store , wanted: dict[ str , Any ] ) -> Record:
	if wanted[ "trigger" ] not in TRIGGERS:
		raise HouseError( "no such trigger" )
	device_id = wanted.get( "device_id" ) or ""
	if device_id and house.get( store , BUCKET_DEVICES , device_id ) is None:
		raise HouseError( "no such device" )
	after , before = wanted.get( "after" ) or "" , wanted.get( "before" ) or ""
	if bool( after ) != bool( before ):
		raise HouseError( "give both the time it starts to apply and the time it stops" )
	if not 0 <= wanted[ "cooldown_seconds" ] <= MAX_COOLDOWN:
		raise HouseError( f"cooldown_seconds must be 0 to {MAX_COOLDOWN}" )
	return {
		"name": house.clean_name( wanted[ "name" ] ) ,
		"enabled": wanted[ "enabled" ] ,
		"trigger": wanted[ "trigger" ] ,
		"device_id": device_id ,
		"app": clean_app( wanted[ "app" ] ) if wanted.get( "app" ) else "" ,
		"after": clean_clock( after ) if after else "" ,
		"before": clean_clock( before ) if before else "" ,
		"days": clean_days( wanted.get( "days" ) or [] ) ,
		"zone": clean_zone( wanted[ "zone" ] ) ,
		"cooldown_seconds": wanted[ "cooldown_seconds" ] ,
		"steps": steps.check( store , wanted[ "steps" ] , scenes=True ) ,
	}


def create( store: Store , wanted: dict[ str , Any ] , user_id: int | None ) -> Record:
	return house.create( store , BUCKET_AUTOMATIONS , { ** _fields( store , wanted ) , "last_at": None , "last_result": "" , "runs": 0 } , user_id , MAX_AUTOMATIONS )


def update( store: Store , automation_id: str , wanted: dict[ str , Any ] , version: int | None ) -> Record | None:
	fields = _fields( store , wanted )
	return house.change( store , BUCKET_AUTOMATIONS , automation_id , lambda record: record.update( fields ) , version )


def add_example( store: Store ) -> None:
	"""One to look at, switched off, for a house that never had any. What a
	house deleted does not come back: only the first device added calls this."""
	if store.all( BUCKET_AUTOMATIONS ):
		return
	create( store , {
		"name": "Headphones start quiet" , "enabled": False , "trigger": HEADPHONES_ON , "zone": "UTC" , "cooldown_seconds": 10 ,
		"steps": [ { "type": "volume" , "level": 30 } ] ,
	} , None )


def applies( record: Record , trigger: str , device_id: str , app: str , now: datetime ) -> bool:
	"""Whether an event sets this one off. The cooldown is the caller's: it
	knows when the last run really was."""
	if not record[ "enabled" ] or record[ "trigger" ] != trigger:
		return False
	if record[ "device_id" ] and record[ "device_id" ] != device_id:
		return False
	if record[ "app" ] and record[ "app" ] != app:
		return False
	local = now.astimezone( ZoneInfo( record[ "zone" ] ) )
	clock , day = local.strftime( "%H:%M" ) , local.weekday()
	after , before = record[ "after" ] , record[ "before" ]
	if after and after <= before and not after <= clock < before:
		return False
	if after and after > before:
		# Over midnight: the small hours belong to the evening before.
		if before <= clock < after:
			return False
		if clock < before:
			day = ( day - 1 ) % 7
	return not record[ "days" ] or day in record[ "days" ]
