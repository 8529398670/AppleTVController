"""Schedules: steps that run at a time. Weekly on chosen days, or once. A sleep
timer is a schedule that runs once and is gone.

Times are what a clock on the wall shows, so each schedule keeps its time zone
and the moment it runs next is worked out from there. Where the clocks jump
over a time, it runs at the moment the clocks jump to."""
from __future__ import annotations

import re
from datetime import datetime , timedelta , timezone
from typing import Any
from zoneinfo import ZoneInfo

from app.core.db import BUCKET_DEVICES , BUCKET_SCHEDULES , Record , Store
from app.devices.driver import KIND_APPLE_TV
from app.models import from_iso , house , steps , to_iso , utc_now
from app.models.house import HouseError

MAX_SCHEDULES = 100
# Later than this and it is skipped: a TV must not switch on in the night
# because the server was down in the evening.
LATE = timedelta( minutes=10 )
SLEEP_MAX_MINUTES = 12 * 60
CLOCK = re.compile( r"([01][0-9]|2[0-3]):[0-5][0-9]" )


def clean_clock( value: str ) -> str:
	if CLOCK.fullmatch( value ) is None:
		raise HouseError( "a time must look like 21:30" )
	return value


def clean_zone( value: str ) -> str:
	try:
		ZoneInfo( value )
	except ( ValueError , OSError , KeyError ):
		raise HouseError( "no such time zone" ) from None
	return value


def clean_days( value: list[ int ] ) -> list[ int ]:
	"""0 is Monday, 6 is Sunday."""
	days = sorted( set( value ) )
	if any( not 0 <= day <= 6 for day in days ):
		raise HouseError( "days must be 0 (Monday) to 6 (Sunday)" )
	return days


def next_run( record: Record , after: datetime ) -> datetime | None:
	"""The first moment after after that a weekly schedule runs, or a once
	schedule's own, if that is still to come."""
	if record.get( "sleep" ) or record.get( "at" ):
		at = from_iso( record[ "at" ] )
		return at if at is not None and at > after else None
	zone = ZoneInfo( record[ "zone" ] )
	hour , minute = ( int( part ) for part in record[ "time" ].split( ":" ) )
	local = after.astimezone( zone )
	for ahead in range( 8 ):
		day = ( local + timedelta( days=ahead ) ).date()
		if day.weekday() not in record[ "days" ]:
			continue
		moment = datetime( day.year , day.month , day.day , hour , minute , tzinfo=zone ).astimezone( timezone.utc )
		if moment > after:
			return moment
	return None


def _named( wanted: list[ dict[ str , Any ] ] ) -> list[ dict[ str , Any ] ]:
	"""Nothing sets a schedule off on a device, so its steps have to say which.
	A scene may have one of its own."""
	for number , step in enumerate( wanted , 1 ):
		if step[ "type" ] in ( "press" , "app" , "volume" , "power" ) and not step.get( "device_id" ):
			raise HouseError( f"step {number}: choose a device" )
	return wanted


def _fields( store: Store , wanted: dict[ str , Any ] ) -> Record:
	once = wanted.get( "at" ) or ""
	days = clean_days( wanted.get( "days" ) or [] )
	if bool( once ) == bool( days ):
		raise HouseError( "give either the days it repeats on, or the one moment it runs" )
	fields: Record = {
		"name": house.clean_name( wanted[ "name" ] ) ,
		"enabled": wanted[ "enabled" ] ,
		"steps": _named( steps.check( store , wanted[ "steps" ] , scenes=True ) ) ,
		"zone": clean_zone( wanted[ "zone" ] ) ,
		"days": days ,
		"time": "" if once else clean_clock( wanted.get( "time" ) or "" ) ,
		"at": None ,
		"sleep": False ,
	}
	if once:
		try:
			at = datetime.fromisoformat( once )
		except ValueError:
			raise HouseError( "at must be a date and time" ) from None
		at = at.replace( tzinfo=ZoneInfo( fields[ "zone" ] ) ) if at.tzinfo is None else at
		if fields[ "enabled" ] and at <= utc_now():
			raise HouseError( "that moment has already passed" )
		fields[ "at" ] = to_iso( at.astimezone( timezone.utc ) )
	fields[ "next_at" ] = to_iso( next_run( fields , utc_now() ) ) if fields[ "enabled" ] else None
	return fields


def create( store: Store , wanted: dict[ str , Any ] , user_id: int ) -> Record:
	return house.create( store , BUCKET_SCHEDULES , { ** _fields( store , wanted ) , "last_at": None , "last_result": "" } , user_id , MAX_SCHEDULES )


def update( store: Store , schedule_id: str , wanted: dict[ str , Any ] , version: int | None ) -> Record | None:
	fields = _fields( store , wanted )
	return house.change( store , BUCKET_SCHEDULES , schedule_id , lambda record: record.update( fields ) , version )


def refresh( store: Store , record_id: str ) -> None:
	"""After a restore: what it missed while it was deleted stays missed."""
	store.update_value( BUCKET_SCHEDULES , record_id , lambda record: record.update( next_at=to_iso( next_run( record , utc_now() ) ) if record[ "enabled" ] else None ) )


def sleep_timer( store: Store , device_id: str , minutes: int , user_id: int ) -> Record | None:
	"""Set a device's sleep timer, in place of the one it had. 0 minutes takes
	it away."""
	if not 0 <= minutes <= SLEEP_MAX_MINUTES:
		raise HouseError( f"minutes must be 0 to {SLEEP_MAX_MINUTES}" )
	device = house.get( store , BUCKET_DEVICES , device_id )
	store.delete_where( BUCKET_SCHEDULES , lambda _key , record: bool( record.get( "sleep" ) ) and record.get( "device_id" ) == device_id )
	if minutes == 0 or device is None:
		return None
	at = to_iso( utc_now() + timedelta( minutes=minutes ) )
	# A speaker has nothing to switch off: it stops playing.
	step = { "type": "power" , "on": False } if device[ "kind" ] == KIND_APPLE_TV else { "type": "press" , "button": "pause" , "action": "tap" }
	return house.create( store , BUCKET_SCHEDULES , {
		"name": "Sleep timer" , "enabled": True , "zone": "UTC" , "days": [] , "time": "" , "at": at , "next_at": at ,
		"sleep": True , "device_id": device_id , "last_at": None , "last_result": "" , "steps": [ { ** step , "device_id": device_id } ] ,
	} , user_id , MAX_SCHEDULES )


def take_due( store: Store , now: datetime ) -> tuple[ list[ Record ] , list[ Record ] ]:
	"""The schedules to run now, and the ones that came too late to. Each is
	moved on to its next time before anyone runs it, so nothing runs twice
	whatever happens next."""
	due: list[ Record ] = []
	missed: list[ Record ] = []
	with store.transaction() as tx:
		for key , record in tx.all( BUCKET_SCHEDULES ):
			at = from_iso( record.get( "next_at" ) )
			if record.get( "deleted_at" ) is not None or not record[ "enabled" ] or at is None or at > now:
				continue
			late = now - at > LATE
			( missed if late else due ).append( dict( record ) )
			if record.get( "sleep" ):
				tx.delete( BUCKET_SCHEDULES , key )
				continue
			upcoming = next_run( record , now )
			record[ "next_at" ] = to_iso( upcoming )
			record[ "enabled" ] = upcoming is not None
			if late:
				record[ "last_at" ] , record[ "last_result" ] = to_iso( now ) , "missed"
			tx.put( BUCKET_SCHEDULES , key , record )
	return due , missed
