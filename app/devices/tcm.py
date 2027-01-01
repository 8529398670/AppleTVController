"""The films Watch TCM has now, and playing one from its link.

The list is from the service behind TCM's website. It is not documented by TCM,
and asks for no key: README.md says what was found out about it. tcm.com's own
pages answer scripts with 403.

TCM's Apple TV app opens on no film from any link (January 2027, tvOS 27.3), so
one is reached with the remote's buttons, by its place in the list:

	1. open TCM, close it, and open it again: now it is at its beginning, with
	   every film and the newest first. Its opening animation takes no presses
	2. 2 down to Films, 1 right to the first film
	3. for a film that is nearer in another order: up and right to the sort
	   menu, OK, down to A to Z or Z to A, OK, then left and down, which is the
	   first film again. The other orders have many ties, so are not used
	4. down and right to the film, COLUMNS to a row, OK for its page, OK for Play

Nothing says what TCM shows, so this is counted, not seen. The title that plays
is compared with the one asked for at the end."""
from __future__ import annotations

import asyncio
import json
import re
import threading
import time
import urllib.request
from datetime import datetime , timezone
from typing import TYPE_CHECKING , Any
from urllib.parse import urlsplit

from app.devices.driver import PLAYING , DeviceError , NotSupportedError

if TYPE_CHECKING:
	from app.devices.hub import Link

APP = "com.tcm.tcm"
# The whole walk to the farthest film, with room for a slow TV.
WATCH_SECONDS = 110
# Its opening animation, and its first page.
LOAD_SECONDS = 20
PLAY_SECONDS = 15
# Films to a row.
COLUMNS = 5
# How far down the sort menu these are. Newest first is what it opens with.
A_TO_Z = 4
Z_TO_A = 5
# The presses that using the sort menu takes, besides going down it.
MENU_PRESSES = 6
HOSTS = frozenset( { "tcm.com" , "www.tcm.com" } )

SERVICE = "https://wme-gep-graphql-prod.wme-digital.com/graphql"
FILM_PAGE = "https://www.tcm.com/watchtcm/titles/"
SECONDS = 8
MAX_BYTES = 5_000_000
# A film is added every few hours, which moves every other one's place.
KEEP_SECONDS = 60 * 60
# How long to leave the service alone after it failed, while an older list is there.
RETRY_SECONDS = 5 * 60
# Far more than it has ever had.
COUNT = 1000

QUERY = (
	"query($q:String!){search(queryString:$q,count:" + str( COUNT ) + ",sort:{field:\"offeringDates.startDate\",order:desc})"
	"{... on Feature{pageAlias{pagePath} title{full} releaseYear releaseDate genres offeringDates{startDate endDate}}}}"
)
CURRENT = "brand:tcm AND offeringDates.endDate:[now TO *] AND offeringDates.startDate:[* TO now]"
_PAGE = re.compile( r"/watchtcm/titles/(\d+)/?" )


def _row( film: dict[ str , Any ] ) -> dict[ str , Any ] | None:
	"""A film as this app tells it, or None for one without a page or dates."""
	page = _PAGE.fullmatch( str( ( film.get( "pageAlias" ) or {} ).get( "pagePath" ) or "" ) )
	title = str( ( film.get( "title" ) or {} ).get( "full" ) or "" )
	offered = film.get( "offeringDates" ) or {}
	if not page or not title or not offered.get( "startDate" ) or not offered.get( "endDate" ):
		return None
	return {
		"id": page[ 1 ] , "title": title , "year": film.get( "releaseYear" ) , "released": film.get( "releaseDate" ) or "" ,
		"genres": [ str( each ) for each in film.get( "genres" ) or [] ] ,
		"added_at": str( offered[ "startDate" ] ) , "expires_at": str( offered[ "endDate" ] ) , "url": FILM_PAGE + page[ 1 ] ,
	}


def fetch() -> list[ dict[ str , Any ] ]:
	"""The current films from TCM, newest first. Blocking."""
	body = json.dumps( { "query": QUERY , "variables": { "q": CURRENT } } ).encode()
	request = urllib.request.Request( SERVICE , data=body , headers={ "Content-Type": "application/json" , "Accept": "application/json" } )
	try:
		with urllib.request.urlopen( request , timeout=SECONDS ) as answer:  # noqa: S310 -- a fixed https address
			films = json.loads( answer.read( MAX_BYTES ) )[ "data" ][ "search" ]
		rows = [ row for row in map( _row , films ) if row ]
	except ( OSError , ValueError , TypeError , KeyError , AttributeError ):
		rows = []
	if not rows:
		raise DeviceError( "TCM did not give its list of films" )
	return rows


class Films:
	"""The list, kept for KEEP_SECONDS. An older one is better than none, so it
	stays when TCM does not answer."""

	def __init__( self ) -> None:
		self._lock = threading.Lock()
		self._rows: list[ dict[ str , Any ] ] = []
		self._updated_at = ""
		self._next = 0.0

	def current( self , fresh: bool = False ) -> tuple[ list[ dict[ str , Any ] ] , str ]:
		"""The films, newest first, and when TCM was last asked. fresh asks it
		now. Blocking."""
		with self._lock:
			if fresh or time.monotonic() >= self._next or not self._rows:
				try:
					self._rows = fetch()
				except DeviceError:
					if not self._rows:
						raise
					self._next = time.monotonic() + RETRY_SECONDS
				else:
					self._updated_at = _now()
					self._next = time.monotonic() + KEEP_SECONDS
			now = _now()
			return [ row for row in self._rows if row[ "expires_at" ] > now ] , self._updated_at


def _now() -> str:
	return datetime.now( timezone.utc ).strftime( "%Y-%m-%dT%H:%M:%SZ" )


FILMS = Films()


def film_id( link: str ) -> str:
	"""The film a tcm.com link names, or ""."""
	try:
		parts = urlsplit( link )
		host = ( parts.hostname or "" ).lower()
	except ValueError:
		return ""
	found = _PAGE.fullmatch( parts.path ) if parts.scheme in ( "http" , "https" ) and host in HOSTS else None
	return found[ 1 ] if found else ""


def way_to( rows: list[ dict[ str , Any ] ] , film: dict[ str , Any ] ) -> tuple[ int , int ]:
	"""How far down the sort menu to go, 0 for leaving it alone, and the
	film's place in that order. The way with the fewest presses."""
	titles = [ row[ "title" ].casefold() for row in rows ]
	title = film[ "title" ].casefold()
	ways = [ ( 0 , rows.index( film ) ) ]
	# Two films with one title: which comes first is not known.
	if titles.count( title ) == 1:
		place = sorted( titles ).index( title )
		ways += [ ( A_TO_Z , place ) , ( Z_TO_A , len( titles ) - 1 - place ) ]
	return min( ways , key=lambda way: way[ 1 ] // COLUMNS + way[ 1 ] % COLUMNS + ( way[ 0 ] + MENU_PRESSES if way[ 0 ] else 0 ) )


def _plain( title: object ) -> str:
	return "".join( each for each in str( title or "" ).casefold() if each.isalnum() )


async def watch( link: "Link" , wanted: str ) -> None:
	"""Walk to the film and play it. NotSupportedError when it did not start."""
	rows , _updated_at = await asyncio.to_thread( FILMS.current , True )
	film = next( ( row for row in rows if row[ "id" ] == wanted ) , None )
	if film is None:
		raise NotSupportedError( "TCM does not have that film right now" )
	menu , place = way_to( rows , film )
	connection = link.hub.connection( link.id )

	async def press( button: str , times: int = 1 , wait: float = 0.5 ) -> None:
		for _time in range( times ):
			await connection.press( button , "tap" )
			await asyncio.sleep( wait )

	# In front first, so that it is the one that gets closed.
	await connection.launch( APP )
	await asyncio.sleep( 4 )
	await connection.close_front()
	await connection.launch( APP )
	await asyncio.sleep( LOAD_SECONDS )
	await press( "down" , 2 , 1.2 )
	await asyncio.sleep( 2 )
	await press( "right" , wait=3 )
	if menu:
		await press( "up" , wait=1.5 )
		await press( "right" , wait=1.5 )
		await press( "select" , wait=2 )
		await press( "down" , menu )
		await press( "select" , wait=4 )
		await press( "left" , wait=1 )
		await press( "down" , wait=1 )
	await press( "down" , place // COLUMNS )
	await press( "right" , place % COLUMNS )
	await asyncio.sleep( 1 )
	await press( "select" , wait=5 )
	await press( "select" )
	until = time.monotonic() + PLAY_SECONDS
	while True:
		now = link.state[ "playing" ] or {}
		if ( link.state[ "app" ] or {} ).get( "id" ) == APP and now.get( "state" ) == PLAYING and now.get( "title" ):
			break
		if time.monotonic() >= until:
			raise NotSupportedError( f"TCM did not start {film[ 'title' ]}. Is it signed in to a TV provider on that TV, and was its remote used meanwhile?" )
		await asyncio.sleep( 0.3 )
	if _plain( now[ "title" ] ) != _plain( film[ "title" ] ):
		raise NotSupportedError( f"TCM started {now[ 'title' ]} instead of {film[ 'title' ]}" )
