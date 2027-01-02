"""Louder speech, set with the remote's buttons in the menu of what plays:
Enhance Dialogue in Apple's player, Dialogue Boost in Prime Video.

No command is known for either: docs/COMMANDS.md, "Sound options", has what was
tried. Nothing says what a menu shows, so this is counted, not seen. Each list
opens on the level that is set, so 3 presses go to its end first.

Apple's player, which Apple's TV app and Tubi use:

	1. up to the player's buttons, 3 left to the first of them, 1 right to the
	   sound button. Without the left, a second time soon after the first starts
	   on the sound button and ends on picture in picture
	2. OK for its menu, OK for Enhance Dialogue
	3. Enhance More is at the top, then Enhance, and Off at the bottom. OK
	4. Back once, which closes the menu. The film plays on throughout

Prime Video:

	1. 2 down: the first only wakes the controls, and going right then would skip
	2. 5 right to the sound button, OK, 3 right to Dialogue Boost, OK
	3. Off is at the top, then Medium, and High. OK
	4. Back once, when the sound has changed and before the menu goes by itself

A film without the option has another menu, as has an ad before one, and
nothing tells them apart.
"""
from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING , Any , Callable

from app.devices.driver import PLAYING , DeviceError

if TYPE_CHECKING:
	from app.devices.driver import Connection

UP , DOWN = [ "up" ] * 3 , [ "down" ] * 3
# The way to the list, and from wherever it opens to each level.
APPLE = ( [ "up" ] + [ "left" ] * 3 + [ "right" , "select" , "select" ] , { "enhance_more": UP , "enhance": UP + [ "down" ] , "off": DOWN } )
PRIME = ( [ "down" ] * 2 + [ "right" ] * 5 + [ "select" ] + [ "right" ] * 3 + [ "select" ] , { "enhance_more": UP + [ "down" ] * 2 , "enhance": UP + [ "down" ] , "off": UP } )
# The apps where these presses were seen to work.
MENUS = { "com.apple.TVWatchList": APPLE , "com.adrise.tubitv": APPLE , "com.amazon.aiv.AIVApp": PRIME }
STEP_SECONDS = 0.8
# Longer before Back in Prime Video, which changes to another sound track.
TRACK_SECONDS = 0.5
# After a press the player's controls stay up for a while, and the first press
# would then mean something else.
HIDDEN_SECONDS = 6.0


def possible( app: dict[ str , str ] | None , playing: dict[ str , Any ] | None ) -> bool:
	"""Whether a film plays in a player whose menu is known."""
	return bool( app and playing and app[ "id" ] in MENUS and playing[ "state" ] == PLAYING and playing[ "media" ] == "video" )


def presses( app: str , level: str ) -> list[ str ]:
	way , levels = MENUS[ app ]
	return way + levels[ level ] + [ "select" , "menu" ]


async def choose( connection: Connection , app: str , level: str , wanted: Callable[ [] , bool ] ) -> None:
	"""wanted turns False when somebody else pressed something, or the film is
	no longer there. Nothing more is pressed then, as it could land anywhere."""
	for button in presses( app , level ):
		if not wanted():
			raise DeviceError( "stopped halfway, as something else happened on the TV. Its sound menu may still be open" )
		if button == "menu" and MENUS[ app ] is PRIME:
			await asyncio.sleep( TRACK_SECONDS )
		await connection.press( button , "tap" )
		await asyncio.sleep( STEP_SECONDS )
