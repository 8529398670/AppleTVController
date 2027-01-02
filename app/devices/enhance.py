"""Enhance Dialogue, set with the remote's buttons in Apple's player.

Apple's TV app and Tubi both use that player, with the same menu.

No command is known for it: docs/COMMANDS.md, "Sound options", has what was
tried. Nothing says what the menu shows, so this is counted, not seen:

	1. up to the player's buttons, 3 left to the first of them, 1 right to the
	   sound button. Without the left, a second time soon after the first starts
	   on the sound button and ends on picture in picture
	   OK for its menu, OK for Enhance Dialogue. Its list opens on the level
	   that is set
	2. 3 up is the top whatever was set: Enhance More. 3 down is the bottom: Off.
	   Enhance is 1 down from the top. Then OK
	3. Back once, which closes the menu. The film plays on throughout

A film without Enhance Dialogue has another menu, as has an ad before one, and
nothing tells them apart.
"""
from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING , Any , Callable

from app.devices.driver import PLAYING , DeviceError

if TYPE_CHECKING:
	from app.devices.driver import Connection

# The apps where these presses were seen to work.
APPS = frozenset( { "com.apple.TVWatchList" , "com.adrise.tubitv" } )
# From wherever the list opens, to each one.
LEVELS = { "enhance_more": [ "up" ] * 3 , "enhance": [ "up" ] * 3 + [ "down" ] , "off": [ "down" ] * 3 }
STEP_SECONDS = 0.8
# After a press the player's controls stay up for a while, and the first "up"
# would then mean something else.
HIDDEN_SECONDS = 6.0


def possible( app: dict[ str , str ] | None , playing: dict[ str , Any ] | None ) -> bool:
	"""Whether a film plays in the player whose menu is known."""
	return bool( app and playing and app[ "id" ] in APPS and playing[ "state" ] == PLAYING and playing[ "media" ] == "video" )


def presses( level: str ) -> list[ str ]:
	return [ "up" , "left" , "left" , "left" , "right" , "select" , "select" ] + LEVELS[ level ] + [ "select" , "menu" ]


async def choose( connection: Connection , level: str , wanted: Callable[ [] , bool ] ) -> None:
	"""wanted turns False when somebody else pressed something, or the film is
	no longer there. Nothing more is pressed then, as it could land anywhere."""
	for button in presses( level ):
		if not wanted():
			raise DeviceError( "stopped halfway, as something else happened on the TV. Its sound menu may still be open" )
		await connection.press( button , "tap" )
		await asyncio.sleep( STEP_SECONDS )
