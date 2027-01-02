"""
The Up Next list of the Apple TV app, as an Apple TV gives it over Companion.

pyatv never asks for it. Each entry is an archived object with the title, how
far it was watched, a picture and a link that the TV plays it with, whichever
app it is in.
"""

import plistlib
import re
from collections import OrderedDict
from typing import Any
from urllib.parse import parse_qs , urlsplit

import aiohttp

REQUEST = "FetchUpNextInfoEvent"
ITEMS , AFTER = "UpNextInfosKey" , "PaginationTokenKey"
TOKEN = re.compile( r"[\w:.\-]{1,200}" )
IDENTIFIER = re.compile( r"[\w.\-]{1,100}" )
KINDS = { 1: "episode" , 2: "movie" , 3: "show" }
TITLE_MAX = 200
DEEPEST = 8

PICTURE_HOST = ".mzstatic.com"
PICTURE_SIZE = ( 480 , 270 )
PICTURE_SECONDS = 8
PICTURE_MAX = 2_000_000
PICTURES_KEPT = 200
# Where each picture is, by entry. Only what a TV listed can be asked for.
_pictures: OrderedDict[ str , str ] = OrderedDict()
PICTURES_KNOWN = 2000
# The pictures themselves, by address, as they are asked for again and again.
_kept: OrderedDict[ str , tuple[ bytes , str ] ] = OrderedDict()


def unpack( raw: bytes ) -> dict[ str , Any ]:
	"""An NSKeyedArchiver object as plain values. Empty when unreadable."""
	try:
		archive = plistlib.loads( raw )
		objects = archive[ "$objects" ]

		def value( of: Any , depth: int ) -> Any:
			if isinstance( of , plistlib.UID ):
				of = objects[ of.data ]
			if depth > DEEPEST or of == "$null":
				return None
			if isinstance( of , dict ):
				if "NS.relative" in of:
					return value( of[ "NS.relative" ] , depth + 1 )
				return { key: value( each , depth + 1 ) for key , each in of.items() if key != "$class" }
			return of

		found = value( archive[ "$top" ][ "root" ] , 0 )
	except Exception:  # noqa: BLE001 -- from the device: not readable is not known
		return {}
	return found if isinstance( found , dict ) else {}


def _picture( template: Any ) -> str:
	"""The address of a picture, or "" for one that is not Apple's."""
	if not isinstance( template , str ):
		return ""
	wide , high = PICTURE_SIZE
	address = template.replace( "{w}" , str( wide ) ).replace( "{h}" , str( high ) ).replace( "{f}" , "jpg" )
	try:
		parts = urlsplit( address )
		return address if parts.scheme == "https" and ( parts.hostname or "" ).endswith( PICTURE_HOST ) else ""
	except ValueError:
		return ""


def _number( value: Any ) -> float | None:
	return float( value ) if isinstance( value , ( int , float ) ) and not isinstance( value , bool ) else None


def read( raw: bytes ) -> dict[ str , Any ] | None:
	"""One entry, or None for one with nothing to show or to open."""
	entry = unpack( raw )
	about = entry.get( "mediaInfo" )
	link = entry.get( "actionURL" )
	if not isinstance( about , dict ) or not isinstance( link , str ):
		return None
	identifier , title = about.get( "identifier" ) , about.get( "title" )
	if not isinstance( title , str ) or not isinstance( identifier , str ) or not IDENTIFIER.fullmatch( identifier ) or not link.startswith( "https://" ):
		return None
	picture = _picture( about.get( "imageURLTemplate" ) )
	if picture:
		_pictures[ identifier ] = picture
		_pictures.move_to_end( identifier )
		while len( _pictures ) > PICTURES_KNOWN:
			_pictures.popitem( last=False )
	season , episode = _number( about.get( "seasonNumber" ) ) , _number( about.get( "episodeNumber" ) )
	progress , left = _number( entry.get( "progress" ) ) , _number( entry.get( "timeRemaining" ) )
	reason = entry.get( "reason" )
	return {
		"id": identifier ,
		"title": title[ :TITLE_MAX ] ,
		"kind": KINDS.get( about.get( "kind" ) , "" ) ,  # type: ignore[arg-type]
		"season": None if season is None else int( season ) ,
		"episode": None if episode is None else int( episode ) ,
		"reason": reason[ :TITLE_MAX ] if isinstance( reason , str ) else "" ,
		"progress": None if progress is None else min( 1.0 , max( 0.0 , progress ) ) ,
		"left": None if left is None else max( 0 , int( left ) ) ,
		"link": link ,
		"plays": "play" in parse_qs( urlsplit( link ).query ).get( "action" , [] ) ,
		"picture": bool( picture ) ,
	}


async def _fetch( address: str ) -> tuple[ bytes , str ] | None:
	timeout = aiohttp.ClientTimeout( total=PICTURE_SECONDS )
	async with aiohttp.ClientSession( timeout=timeout ) as session , session.get( address , allow_redirects=False ) as answer:
		if answer.status != 200:
			return None
		body = bytearray()
		async for part in answer.content.iter_any():
			body += part
			if len( body ) > PICTURE_MAX:
				return None
		return bytes( body ) , answer.content_type


def known( identifier: str ) -> bool:
	return identifier in _pictures


def remember( identifier: str , template: Any ) -> bool:
	"""Lets the picture of a person or song be asked for the same way. False
	when there is none."""
	address = _picture( template )
	if not address or not IDENTIFIER.fullmatch( identifier ):
		return False
	_pictures[ identifier ] = address
	_pictures.move_to_end( identifier )
	while len( _pictures ) > PICTURES_KNOWN:
		_pictures.popitem( last=False )
	return True


async def picture( identifier: str ) -> tuple[ bytes , str ] | None:
	"""None for an entry no TV has listed, or when Apple does not answer."""
	address = _pictures.get( identifier , "" )
	if not address:
		return None
	if address in _kept:
		_kept.move_to_end( address )
		return _kept[ address ]
	try:
		found = await _fetch( address )
	except ( aiohttp.ClientError , OSError , TimeoutError , ValueError ):
		return None
	if found is not None:
		_kept[ address ] = found
		while len( _kept ) > PICTURES_KEPT:
			_kept.popitem( last=False )
	return found
