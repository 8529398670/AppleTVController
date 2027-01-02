"""Past the question Disney+ opens with: who is watching.

A link waits behind that question when the app was closed. An app that is
already open goes straight to the film, where the same OK would pause it. What
tells them apart is the player: Disney+ has one the TV knows of only once it is
past the question. So OK is pressed while Disney+ is in front without one.

docs/tv/DisneyPlus.md has the times this was measured at.
"""
from __future__ import annotations

import asyncio
import time
from typing import TYPE_CHECKING , Callable
from urllib.parse import parse_qs , urlsplit

if TYPE_CHECKING:
	from app.devices.driver import Connection

APP = "com.disney.disneyplus"
# The profiles in a row. Disney+ allows 7.
MAX_PROFILE = 7
# How long a link has to bring Disney+ to the front, by way of Apple's TV app.
FRONT_SECONDS = 12.0
# The question shows 6 seconds after that. An OK before it is lost.
ASKED_SECONDS = 8.0
# Its player is there 2 seconds after an OK that worked.
AGAIN_SECONDS = 6.0
STEP_SECONDS = 0.4
LOOK_SECONDS = 0.2


def tries( link: str ) -> int:
	"""How often OK may be pressed for a link: twice where something plays
	after it, once for any other page, where a second OK would choose what is
	on it. 0 for a link that does not open Disney+."""
	try:
		parts = urlsplit( link )
		host = ( parts.hostname or "" ).lower()
	except ValueError:
		return 0
	if host == "tv.apple.com":
		return 2 if parse_qs( parts.query ).get( "action" ) == [ "play" ] else 0
	if host == "disneyplus.com" or host.endswith( ".disneyplus.com" ):
		return 2 if any( part in parts.path for part in ( "/play/" , "/video/" , "/entity-" ) ) else 1
	return 0


async def choose( connection: Connection , profile: int , presses: int , wanted: Callable[ [] , bool ] ) -> bool:
	"""Answers whether it pressed anything. wanted turns False when somebody
	else has taken over."""
	until = time.monotonic() + FRONT_SECONDS
	while connection.front() != APP:
		if time.monotonic() > until or not wanted():
			return False
		await asyncio.sleep( LOOK_SECONDS )
	pressed = False
	for wait in ( ASKED_SECONDS , AGAIN_SECONDS )[ :presses ]:
		until = time.monotonic() + wait
		while time.monotonic() < until:
			if not wanted() or connection.front() != APP or connection.has_player( APP ):
				return pressed
			await asyncio.sleep( LOOK_SECONDS )
		# The first is picked when the question shows. A second try starts from
		# wherever the one before it got to.
		steps = ( [ "left" ] * ( profile - 1 ) if pressed else [] ) + [ "right" ] * ( profile - 1 )
		for button in steps:
			await connection.press( button , "tap" )
			await asyncio.sleep( STEP_SECONDS )
		await connection.press( "select" , "tap" )
		pressed = True
	return pressed
