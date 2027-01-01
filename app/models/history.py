"""What was watched and listened to: one entry per title per sitting.

Time paused is not time watched. Going back to the same title within
MERGE carries on with its entry, so a break to make tea is not two."""
from __future__ import annotations

from datetime import datetime , timedelta
from typing import Any

from app.core.db import BUCKET_HISTORY , Record , Store
from app.models import from_iso , house , to_iso , utc_now

MAX_ENTRIES = 100_000
MERGE = timedelta( minutes=30 )
# Less than this is somebody choosing what to watch.
LEAST_SECONDS = 30
TITLE_MAX = 300
WHAT = ( "app_id" , "title" , "artist" , "album" , "series" , "season" , "episode" )


def what_of( playing: dict[ str , Any ] , app: dict[ str , str ] | None ) -> Record:
	"""The part of an entry that says what it is."""
	return {
		"app_id": ( app or {} ).get( "id" , "" ) ,
		"app_name": ( app or {} ).get( "name" , "" ) ,
		"title": playing[ "title" ][ :TITLE_MAX ] ,
		"artist": playing[ "artist" ][ :TITLE_MAX ] ,
		"album": playing[ "album" ][ :TITLE_MAX ] ,
		"series": playing[ "series" ][ :TITLE_MAX ] ,
		"season": playing[ "season" ] ,
		"episode": playing[ "episode" ] ,
		"media": playing[ "media" ] ,
	}


def same( one: Record , other: Record ) -> bool:
	return all( one.get( key ) == other.get( key ) for key in WHAT )


def recent( store: Store , device_id: str , what: Record , now: datetime ) -> Record | None:
	"""The entry a title goes on with: the same one on the same device, not
	long ago."""
	for record in reversed( house.listed( store , BUCKET_HISTORY ) ):
		ended = from_iso( record[ "ended_at" ] )
		if record[ "device_id" ] == device_id and same( record , what ) and ended is not None and now - ended <= MERGE:
			return record
	return None


def begin( store: Store , device_id: str , device_name: str , what: Record , started: datetime , ended: datetime , seconds: float , total: int | None ) -> Record:
	return house.create( store , BUCKET_HISTORY , {
		** what , "device_id": device_id , "device_name": device_name , "total": total ,
		"started_at": to_iso( started ) , "ended_at": to_iso( ended ) , "seconds": round( seconds ) ,
	} , None , MAX_ENTRIES )


def extend( store: Store , entry_id: str , ended: datetime , seconds: float , total: int | None ) -> bool:
	"""False once the entry is gone, so its watcher can let go of it."""
	record = house.note( store , BUCKET_HISTORY , entry_id , { "ended_at": to_iso( ended ) , "seconds": round( seconds ) , "total": total } )
	return record is not None


def expire( store: Store , days: int ) -> int:
	oldest = to_iso( utc_now() - timedelta( days=days ) ) or ""
	return store.delete_where( BUCKET_HISTORY , lambda _key , record: record[ "ended_at" ] < oldest )
