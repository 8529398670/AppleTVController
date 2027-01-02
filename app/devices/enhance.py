"""Enhance Dialogue, set with the remote's buttons in the player of Apple's TV app.

No command is known for it: docs/COMMANDS.md, "Sound options", has what was
tried. Nothing says what the menu shows, so this is counted, not seen:

	1. up and right to the sound button, OK for its menu, OK for Enhance
	   Dialogue. Its list opens on the level that is set
	2. 3 up, which is the top whatever was set: Enhance More. Then down to the
	   one that is wanted, and OK
	3. Back once, which closes the menu. The film plays on throughout

A film without Enhance Dialogue has another menu, and nothing tells them apart.
"""
from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING , Any , Callable

from app.devices.driver import PLAYING , DeviceError

if TYPE_CHECKING:
	from app.devices.driver import Connection

APP = "com.apple.TVWatchList"
# How far down the list each one is.
LEVELS = { "enhance_more": 0 , "enhance": 1 , "off": 2 }
STEP_SECONDS = 0.8
# After a press the player's controls stay up for a while, and the first "up"
# would then mean something else.
HIDDEN_SECONDS = 6.0


def possible( app: dict[ str , str ] | None , playing: dict[ str , Any ] | None ) -> bool:
	"""Whether a film plays in the player whose menu is known."""
	return bool( app and playing and app[ "id" ] == APP and playing[ "state" ] == PLAYING and playing[ "media" ] == "video" )


def presses( level: str ) -> list[ str ]:
	return [ "up" , "right" , "select" , "select" ] + [ "up" ] * 3 + [ "down" ] * LEVELS[ level ] + [ "select" , "menu" ]


async def choose( connection: Connection , level: str , wanted: Callable[ [] , bool ] ) -> None:
	"""wanted turns False when somebody else pressed something, or the film is
	no longer there. Nothing more is pressed then, as it could land anywhere."""
	for button in presses( level ):
		if not wanted():
			raise DeviceError( "stopped halfway, as something else happened on the TV. Its sound menu may still be open" )
		await connection.press( button , "tap" )
		await asyncio.sleep( STEP_SECONDS )
