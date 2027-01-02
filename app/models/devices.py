"""The devices this house has added, with the keys they gave when they were
paired.

A pairing key controls the device from anywhere on the home network, so it is
sealed on its own inside the record (like a webhook's secret), and nothing but
credentials_of ever opens it: no route answers it and no log line holds it."""
from __future__ import annotations

import ipaddress
import json
from typing import Any

from app.core import encryption
from app.core.db import BUCKET_DEVICES , Record , Store
from app.devices.driver import Found
from app.models import house
from app.models.house import HouseError

MAX_DEVICES = 40
MAX_FAVORITES = 24
TAILSCALE = ipaddress.IPv4Network( "100.64.0.0/10" )
MAX_APPS = 400
APP_MAX = 2000


class AlreadyAddedError( HouseError ):
	def __init__( self ) -> None:
		super().__init__( "that device is already added" )


def clean_address( value: str ) -> str:
	"""An address on a home network, or a Tailscale one (100.64.0.0/10), which
	only this server's own tailnet has. Anything else is refused: this server
	opens connections to it, and must not be a way to reach the rest."""
	try:
		address = ipaddress.IPv4Address( value.strip() )
	except ValueError:
		raise HouseError( "the address must be an IPv4 address like 192.168.1.20" ) from None
	if not ( address.is_private or address in TAILSCALE ) or address.is_loopback or address.is_link_local or address.is_multicast or address.is_unspecified:
		raise HouseError( "the address must be one on your home network, or a Tailscale address" )
	return str( address )


def clean_app( value: str ) -> str:
	"""An app's id (com.netflix.Netflix) or a link an app opens. A web
	address may leave out its https://."""
	app = value.strip()
	host , slash , _rest = app.partition( "/" )
	if slash and "." in host and ":" not in host:
		app = "https://" + app
	if not app or len( app ) > APP_MAX or any( ord( each ) < 33 or ord( each ) == 127 for each in app ):
		raise HouseError( f"app must be an app id or a link, up to {APP_MAX} characters with no spaces" )
	return app


def _seal( store: Store , credentials: dict[ str , str ] ) -> str:
	return encryption.xchacha_encrypt_string( encryption.subkey( store.root , encryption.PURPOSE_DEVICES ) , json.dumps( credentials ) ) if credentials else ""


def credentials_of( store: Store , record: Record ) -> dict[ str , str ]:
	sealed = record.get( "credentials" ) or ""
	return json.loads( encryption.xchacha_decrypt_string( encryption.subkey( store.root , encryption.PURPOSE_DEVICES ) , sealed ) ) if sealed else {}


def add( store: Store , found: Found , name: str , manual: bool , user_id: int | None , credentials: dict[ str , str ] | None = None ) -> Record:
	"""manual is an address typed in by hand: it is kept as it is, since
	nothing will announce a new one."""
	for record in house.listed( store , BUCKET_DEVICES ):
		if record[ "identifier" ] == found.id or ( found.group_id and record.get( "group_id" ) == found.group_id ):
			raise AlreadyAddedError()
	return house.create( store , BUCKET_DEVICES , {
		"name": house.clean_name( name or found.group_name or found.name ) ,
		"kind": found.kind ,
		"model": found.model ,
		"identifier": found.id ,
		"group_id": found.group_id ,
		"address": found.address ,
		"manual": manual ,
		"credentials": _seal( store , credentials or {} ) ,
		"paired": sorted( credentials or {} ) ,
		"favorites": [] ,
		"disney_profile": 0 ,
		"soft_sleep": False ,
		"apps": [] ,
	} , user_id , MAX_DEVICES )


def set_credential( store: Store , device_id: str , protocol: str , key: str ) -> Record | None:
	def mutate( record: Record ) -> None:
		credentials = credentials_of( store , record )
		credentials[ protocol ] = key
		record[ "credentials" ] = _seal( store , credentials )
		record[ "paired" ] = sorted( credentials )

	return house.change( store , BUCKET_DEVICES , device_id , mutate )


def moved( store: Store , device_id: str , address: str ) -> None:
	house.note( store , BUCKET_DEVICES , device_id , { "address": address } )


def keep_apps( store: Store , device_id: str , apps: list[ dict[ str , str ] ] ) -> None:
	"""The device's app list, kept so that screens have names while it sleeps."""
	house.note( store , BUCKET_DEVICES , device_id , { "apps": apps[ :MAX_APPS ] } )


def set_favorites( store: Store , device_id: str , apps: list[ str ] ) -> Record | None:
	if len( apps ) > MAX_FAVORITES:
		raise HouseError( f"at most {MAX_FAVORITES} favorites" )
	cleaned = list( dict.fromkeys( clean_app( each ) for each in apps ) )
	return house.change( store , BUCKET_DEVICES , device_id , lambda record: record.update( favorites=cleaned ) )


def set_disney_profile( store: Store , device_id: str , profile: int ) -> Record | None:
	return house.change( store , BUCKET_DEVICES , device_id , lambda record: record.update( disney_profile=profile ) )


def set_soft_sleep( store: Store , device_id: str , on: bool ) -> Record | None:
	return house.change( store , BUCKET_DEVICES , device_id , lambda record: record.update( soft_sleep=on ) )


def parse_pyatv_conf( raw: str ) -> dict[ str , dict[ str , str ] ]:
	"""pyatv's own storage file: each device's keys, by every identifier it
	goes by. What it says beyond that is left alone."""
	try:
		listed: Any = json.loads( raw )[ "devices" ]
		found: dict[ str , dict[ str , str ] ] = {}
		for device in listed:
			protocols = device[ "protocols" ]
			keys = { name: protocols[ name ][ "credentials" ] for name in ( "airplay" , "companion" ) if ( protocols.get( name ) or {} ).get( "credentials" ) }
			identifiers = [ ( protocols.get( name ) or {} ).get( "identifier" ) for name in protocols ]
			if keys and all( isinstance( key , str ) and len( key ) < 2000 for key in keys.values() ):
				for identifier in identifiers:
					if isinstance( identifier , str ):
						found[ identifier.upper() ] = keys
	except ( ValueError , KeyError , TypeError , AttributeError ):
		raise HouseError( "that is not a pyatv.conf file" ) from None
	if not found:
		raise HouseError( "that pyatv.conf has no pairing keys in it" )
	return found
