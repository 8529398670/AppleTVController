"""Opening a Spotify link in Spotify's Apple TV app.

That app takes no links: spotify: ones in every form people report, and the
web addresses, were refused (January 2027, tvOS 27.3). So what the link names
is looked up on Spotify's public pages, and found the way a person would, with
the remote's buttons:

	1. open Spotify
	2. up to its top row, all the way right to the account, and 2 left: Search.
	   (Counted from the right, as what plays now comes and goes on the left.)
	   OK opens its keyboard, which the TV says. If it did not, Spotify was
	   on its full-screen player or deep in a page: back once, and again
	3. type the name, which is checked too
	4. 1 down to the kinds of result, left to All, 1 right, OK. Spotify puts
	   the kind that fits the search best right after All, and the others in
	   an order that changes with it, so that one is taken to be the link's
	5. down and left to the first result, OK for its page, OK for its Play

Nothing says what Spotify shows, so 4 and 5 are counted, not seen: when Spotify
moves something, SEARCH_FROM_RIGHT and the presses in watch() are what to
change. Another remote used meanwhile throws the count off. The first result is
what plays, which for a playlist with a common name can be somebody else's.
Searching for the id (spotify:playlist:...) finds nothing."""
from __future__ import annotations

import asyncio
import json
import re
import time
import urllib.request
from html import unescape
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

from app.devices.driver import PLAYING , DeviceError , NotSupportedError

if TYPE_CHECKING:
	from app.devices.hub import Link

APP = "com.spotify.client"
# The whole walk, with room for a slow TV and for asking Spotify first.
WATCH_SECONDS = 90
LOOKUP_SECONDS = 8
LOOKUP_BYTES = 2_000_000
KEYBOARD_SECONDS = 2.5
# How many to the left of the top row's last item Search is.
SEARCH_FROM_RIGHT = 2
# Times to look for it, with a press of back between them.
SEARCH_TRIES = 3
QUERY_MAX = 80
# A result may play at once, or open a page with a Play of its own.
RESULT_SECONDS = 4.0
PLAY_SECONDS = 8.0

KINDS = ( "album" , "artist" , "episode" , "playlist" , "show" , "track" )
# How many kinds the search page has, All and Videos among them.
FILTERS = 8
# The kinds whose page says who made it, which makes the search exact.
CREDITED = frozenset( { "album" , "track" , "episode" } )
HOSTS = frozenset( { "open.spotify.com" , "play.spotify.com" } )
_ITEM = re.compile( rf"(?:^|[:/])({'|'.join( KINDS )})[:/]([A-Za-z0-9]{{22}})/?$" )
_ABOUT = re.compile( r'<meta property="og:description" content="([^"]*)"' )


def item( link: str ) -> tuple[ str , str ] | None:
	"""The kind and id a Spotify link names, or None when it is to something else."""
	try:
		parts = urlsplit( link )
		host = ( parts.hostname or "" ).lower()
	except ValueError:
		return None
	if parts.scheme != "spotify" and not ( parts.scheme in ( "http" , "https" ) and host in HOSTS ):
		return None
	path = f"{parts.netloc}{parts.path}" if parts.scheme == "spotify" else parts.path
	found = _ITEM.search( path )
	return ( found[ 1 ] , found[ 2 ] ) if found else None


def _get( url: str ) -> str:
	request = urllib.request.Request( url , headers={ "User-Agent": "Mozilla/5.0" } )
	with urllib.request.urlopen( request , timeout=LOOKUP_SECONDS ) as answer:  # noqa: S310 -- always https://open.spotify.com
		return str( answer.read( LOOKUP_BYTES ).decode( "utf-8" , "replace" ) )


def look_up( kind: str , spotify_id: str ) -> str:
	"""What to search for: the title, and who it is by where that is known."""
	page = f"https://open.spotify.com/{kind}/{spotify_id}"
	try:
		title = str( json.loads( _get( f"https://open.spotify.com/oembed?url={page}" ) ).get( "title" ) or "" )
	except ( OSError , ValueError , AttributeError ):
		title = ""
	title = " ".join( title.split() )
	if not title:
		raise DeviceError( "Spotify did not say what that link is. Is it private, or mistyped?" )
	by = ""
	if kind in CREDITED:
		try:
			about = _ABOUT.search( _get( page ) )
		except OSError:
			about = None
		# "Charli xcx · Album · 2024 · 15 songs"
		first , dot , _rest = unescape( about[ 1 ] ).partition( " · " ) if about else ( "" , "" , "" )
		by = first.strip() if dot else ""
	return f"{title} {by}"[ :QUERY_MAX ].strip()


async def watch( link: "Link" , kind: str , spotify_id: str ) -> None:
	"""Find it and play it. NotSupportedError when the search did not open."""
	wanted = await asyncio.to_thread( look_up , kind , spotify_id )
	connection = link.hub.connection( link.id )

	async def press( button: str , times: int = 1 , wait: float = 0.3 ) -> None:
		for _time in range( times ):
			await connection.press( button , "tap" )
			await asyncio.sleep( wait )

	async def keyboard() -> bool:
		until = time.monotonic() + KEYBOARD_SECONDS
		while not link.state[ "typing" ] and time.monotonic() < until:
			await asyncio.sleep( 0.2 )
		return bool( link.state[ "typing" ] )

	def playing() -> tuple[ object , ... ] | None:
		"""What Spotify plays, or None."""
		now = link.state[ "playing" ] or {}
		if ( link.state[ "app" ] or {} ).get( "id" ) != APP or now.get( "state" ) != PLAYING:
			return None
		return ( now.get( "title" ) , now.get( "artist" ) )

	before = playing()

	async def started( seconds: float ) -> bool:
		until = time.monotonic() + seconds
		while time.monotonic() < until:
			if playing() not in ( None , before ):
				return True
			await asyncio.sleep( 0.3 )
		return False

	for attempt in range( SEARCH_TRIES ):
		if attempt:
			await press( "menu" , wait=1.5 )
		# Back may have left Spotify: this returns to it, or does nothing.
		await connection.launch( APP )
		await asyncio.sleep( 2.5 )
		await press( "up" , 5 )
		await press( "right" , 6 )
		await press( "left" , SEARCH_FROM_RIGHT , 0.6 )
		await press( "select" )
		if await keyboard():
			break
	else:
		raise NotSupportedError( "Spotify's search did not open. Is Spotify signed in on that TV, and was its remote used meanwhile?" )
	await connection.write_text( wanted , "set" )
	await asyncio.sleep( 1.5 )
	if ( await connection.text() ).lower() != wanted.lower():
		raise NotSupportedError( "Spotify's search did not take the name" )
	await press( "down" , wait=0.8 )
	await press( "left" , FILTERS )
	await press( "right" , wait=0.5 )
	await press( "select" , wait=2 )
	await press( "down" , wait=0.6 )
	await press( "left" , 7 )
	await press( "select" )
	if await started( RESULT_SECONDS ):
		return
	await press( "select" )
	if not await started( PLAY_SECONDS ):
		raise NotSupportedError( f"Spotify started nothing new for {wanted}. It is found by its name, so a name that is very short, common or only an emoji may not work" )
