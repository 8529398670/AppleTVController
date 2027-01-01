"""The films Watch TCM has now, from the service behind TCM's website.

It is not documented by TCM, and asks for no key: README.md says what was found
out about it. tcm.com's own pages answer scripts with 403."""
from __future__ import annotations

import json
import re
import threading
import time
import urllib.request
from datetime import datetime , timezone
from typing import Any

from app.devices.driver import DeviceError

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

	def current( self ) -> tuple[ list[ dict[ str , Any ] ] , str ]:
		"""The films, newest first, and when TCM was last asked. Blocking."""
		with self._lock:
			if time.monotonic() >= self._next or not self._rows:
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
