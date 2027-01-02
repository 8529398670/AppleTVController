"""The headphones an Apple TV here has been heard with, or that were added by
their Bluetooth address, and what the app may do with them by itself."""
from __future__ import annotations

import re
from typing import Any

from app.core.db import BUCKET_DEVICES , BUCKET_HEADPHONES , Record , Store
from app.devices.driver import KIND_APPLE_TV
from app.models import house
from app.models.house import HouseError

MAX_HEADPHONES = 40
LIMIT_MAX = 10
ADDRESS = re.compile( r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}" )
# How new ones start: connected by hand, and never by the app itself.
SETTINGS: Record = {
	"enabled": True , "device_id": "" , "on_power": False , "on_play": False , "bring_back": False , "automations": True , "limit": 3 ,
}


class AlreadyKnownError( HouseError ):
	def __init__( self ) -> None:
		super().__init__( "those headphones are already in the list" )


def clean_address( value: str ) -> str:
	address = value.strip().upper().replace( "-" , ":" )
	if not ADDRESS.fullmatch( address ):
		raise HouseError( "the address must be a Bluetooth address like 34:0E:22:00:00:01" )
	return address


def by_address( store: Store , address: str ) -> Record | None:
	return next( ( each for each in house.listed( store , BUCKET_HEADPHONES ) if each[ "address" ] == address ) , None )


def add( store: Store , address: str , name: str , user_id: int | None ) -> Record:
	address = clean_address( address )
	if by_address( store , address ) is not None:
		raise AlreadyKnownError()
	return house.create( store , BUCKET_HEADPHONES , { ** SETTINGS , "address": address , "name": house.clean_name( name ) } , user_id , MAX_HEADPHONES )


def remember( store: Store , address: str , name: str ) -> Record:
	"""Heard on a TV: kept from then on, under the name the TV gives them."""
	name = " ".join( name.split() )[ :house.NAME_MAX ] or address
	record = by_address( store , address )
	if record is None:
		return add( store , address , name , None )
	if record[ "name" ] != name:
		return house.note( store , BUCKET_HEADPHONES , record[ "id" ] , { "name": name } ) or record
	return record


def update( store: Store , headphones_id: str , wanted: dict[ str , Any ] , version: int | None ) -> Record | None:
	fields = { key: wanted[ key ] for key in SETTINGS }
	if fields[ "device_id" ]:
		device = house.get( store , BUCKET_DEVICES , fields[ "device_id" ] )
		if device is None or device[ "kind" ] != KIND_APPLE_TV:
			raise HouseError( "no such Apple TV" )
	elif fields[ "on_power" ] or fields[ "on_play" ] or fields[ "bring_back" ]:
		raise HouseError( "choose the TV they belong to first" )
	return house.change( store , BUCKET_HEADPHONES , headphones_id , lambda record: record.update( fields ) , version )


def restore( store: Store , headphones_id: str ) -> Record:
	gone = store.get( BUCKET_HEADPHONES , headphones_id )
	if gone is not None and by_address( store , gone[ "address" ] ) is not None:
		raise AlreadyKnownError()
	return house.restore( store , BUCKET_HEADPHONES , headphones_id )
