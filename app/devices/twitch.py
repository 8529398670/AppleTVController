"""Opening a channel in Twitch's Apple TV app.

That app takes no links: the web addresses, the twitch:// ones Twitch documents
for phones and every guess tried (January 2027, tvOS 27.3) were refused. So the
channel is looked up the way a person would, with the remote's buttons:

	1. back, Home, then open Twitch
	2. up to its top row, all the way left, and 3 right: Search
	   (the gear after it is Settings)
	3. OK for the search page, OK again for the box's keyboard
	   (down from the box is the list of recent searches)
	4. type the channel. The TV says when the keyboard is open and what is in
	   the box, so this step is checked
	5. 3 down and 1 right from the letter A: the keyboard's search key
	6. 1 right and OK, then OK on the first result

Nothing says what Twitch shows, so 2, 5 and 6 are counted, not seen. When
Twitch moves something, SEARCH_TAB and the presses in watch() are what to
change. It takes about 40 seconds, and another remote used meanwhile throws the
count off. A channel that is not live ends at its page."""
from __future__ import annotations

import asyncio
import re
import time
from typing import TYPE_CHECKING
from urllib.parse import parse_qs , urlsplit

from app.devices.driver import NotSupportedError

if TYPE_CHECKING:
	from app.devices.hub import Link

APP = "tv.twitch"
# How many to the right of the top row's first item Search is.
SEARCH_TAB = 3
# The whole walk, with room for a slow TV.
WATCH_SECONDS = 80
KEYBOARD_SECONDS = 4.0

HOSTS = frozenset( { "twitch.tv" , "www.twitch.tv" , "m.twitch.tv" } )
# Pages of twitch.tv's own, where a channel's name would be.
NOT_CHANNELS = frozenset( {
	"directory" , "downloads" , "drops" , "inventory" , "jobs" , "login" , "prime" , "search" , "settings" , "signup" ,
	"store" , "subscriptions" , "turbo" , "videos" , "wallet" ,
} )
_CHANNEL = re.compile( r"[A-Za-z0-9][A-Za-z0-9_]{1,24}" )


def channel( link: str ) -> str:
	"""The channel a link is to, or "" when it is to something else."""
	try:
		parts = urlsplit( link )
		host = ( parts.hostname or "" ).lower()
	except ValueError:
		return ""
	query = parse_qs( parts.query )
	path = parts.path.strip( "/" )
	if parts.scheme == "twitch":
		name = path if host in ( "stream" , "channel" ) else ( query.get( "stream" ) or query.get( "channel" ) or [ "" ] )[ 0 ]
	elif host == "player.twitch.tv":
		name = query.get( "channel" , [ "" ] )[ 0 ]
	else:
		name = path if host in HOSTS else ""
	return name if _CHANNEL.fullmatch( name ) and name.lower() not in NOT_CHANNELS else ""


async def watch( link: "Link" , name: str ) -> None:
	"""Walk to the channel. NotSupportedError when the search did not open."""
	connection = link.hub.connection( link.id )

	async def press( button: str , times: int = 1 , wait: float = 0.5 ) -> None:
		for _time in range( times ):
			await connection.press( button , "tap" )
			await asyncio.sleep( wait )

	async def keyboard( is_open: bool ) -> bool:
		until = time.monotonic() + KEYBOARD_SECONDS
		while link.state[ "typing" ] is not is_open and time.monotonic() < until:
			await asyncio.sleep( 0.2 )
		return link.state[ "typing" ] is is_open

	await press( "menu" , wait=1.5 )
	await press( "home" , wait=2 )
	await connection.launch( APP )
	await asyncio.sleep( 4 )
	await press( "up" , 5 )
	await press( "left" , 7 , 0.4 )
	await asyncio.sleep( 0.5 )
	await press( "right" , SEARCH_TAB , 0.9 )
	await press( "select" , wait=2.5 )
	if not link.state[ "typing" ]:
		await press( "select" )
	if not await keyboard( True ):
		raise NotSupportedError( "Twitch's search did not open. Is Twitch signed in on that TV, and was its remote used meanwhile?" )
	await connection.write_text( name , "set" )
	await asyncio.sleep( 1.2 )
	if ( await connection.text() ).lower() != name.lower():
		raise NotSupportedError( "Twitch's search did not take the channel's name" )
	await press( "down" , 3 , 0.7 )
	await press( "right" , wait=0.8 )
	await press( "select" )
	if not await keyboard( False ):
		raise NotSupportedError( "Twitch's search did not start" )
	await asyncio.sleep( 2 )
	await press( "right" , wait=0.9 )
	await press( "select" , wait=5 )
	await press( "select" )
