"""What the records of the house share: scenes, schedules, automations and the
history are all lists that belong to everyone in the instance, edited in place
and deleted with a way back. One set of rules for the four of them.

Each record has an id, when it was made and by whom, and a version that goes up
with every edit, so two people editing one do not overwrite each other without
knowing (StaleRecordError)."""
from __future__ import annotations

from typing import Callable

from app.core import encryption
from app.core.db import Record , Store
from app.models import RestoreGoneError , deleted_long_ago , mark_deleted , to_iso , unmark_deleted , utc_now
from app.models.user_data import register_user_data_not_copied
from app.models.users import get_owner_id

NAME_MAX = 60

for _name in ( "devices" , "scenes" , "schedules" , "automations" , "history" ):
	register_user_data_not_copied( _name , "belongs to the house, not to an account" )


class HouseError( ValueError ):
	"""What is wrong with something submitted, worded for whoever sent it."""


class StaleRecordError( Exception ):
	def __init__( self ) -> None:
		super().__init__( "it was changed somewhere else in the meantime" )


def clean_name( value: str , what: str = "name" ) -> str:
	name = " ".join( value.split() )
	if not 1 <= len( name ) <= NAME_MAX or any( ord( each ) < 32 for each in name ):
		raise HouseError( f"{what} must be 1-{NAME_MAX} characters" )
	return name


def create( store: Store , bucket: str , fields: Record , user_id: int | None , limit: int ) -> Record:
	"""limit is how many of these a house may have: plenty for anyone, and an
	end to a script gone wrong."""
	record: Record = {
		** fields ,
		"id": encryption.url_token( 12 ) ,
		"created_at": to_iso( utc_now() ) ,
		"created_by": user_id ,
		"version": 1 ,
		"deleted_at": None ,
		"deleted_by": None ,
	}
	with store.transaction() as tx:
		if sum( 1 for _key , each in tx.all( bucket ) if each.get( "deleted_at" ) is None ) >= limit:
			raise HouseError( f"there can be at most {limit} of these" )
		tx.put( bucket , record[ "id" ] , record )
	return record


def get( store: Store , bucket: str , record_id: str ) -> Record | None:
	"""One record, unless it is deleted."""
	record = store.get( bucket , record_id )
	return None if record is None or record.get( "deleted_at" ) is not None else record


def listed( store: Store , bucket: str ) -> list[ Record ]:
	"""Every record not deleted, oldest first."""
	rows = [ record for _key , record in store.all( bucket ) if record.get( "deleted_at" ) is None ]
	return sorted( rows , key=lambda each: ( each.get( "created_at" ) or "" , each[ "id" ] ) )


def change( store: Store , bucket: str , record_id: str , mutate: Callable[ [ Record ] , None ] , version: int | None = None ) -> Record | None:
	"""An edit by a person: None for no such record. With version, only while
	it is still the one they were looking at."""
	missing = False

	def apply( record: Record ) -> None:
		nonlocal missing
		if record.get( "deleted_at" ) is not None:
			missing = True
			return
		if version is not None and record.get( "version" , 1 ) != version:
			raise StaleRecordError()
		mutate( record )
		record[ "version" ] = record.get( "version" , 1 ) + 1

	record = store.update_value( bucket , record_id , apply )
	return None if missing else record


def note( store: Store , bucket: str , record_id: str , fields: Record ) -> Record | None:
	"""Something the server writes down about a record (when it last ran).
	It is not an edit, so the version stays."""
	return store.update_value( bucket , record_id , lambda record: record.update( fields ) )


def delete( store: Store , bucket: str , record_id: str , actor_id: int ) -> Record | None:
	if get( store , bucket , record_id ) is None:
		return None
	return store.update_value( bucket , record_id , lambda record: mark_deleted( record , actor_id ) )


def restore( store: Store , bucket: str , record_id: str , actor_id: int , actor_is_admin: bool ) -> Record:
	"""Raises a RestoreError (app/models) when it cannot be put back."""
	owner_id = get_owner_id( store )
	record = store.update_value( bucket , record_id , lambda each: unmark_deleted( each , actor_id , actor_is_admin , owner_id ) )
	if record is None:
		raise RestoreGoneError()
	return record


def purge( store: Store , bucket: str ) -> int:
	return store.delete_where( bucket , lambda _key , record: deleted_long_ago( record ) )
