"""Writes the history: how long each title really played on one device.

A sitting is one title. While it plays the clock runs, paused it stops, and a
different title ends it. It is saved once a minute while it lasts, so a server
that stops in the middle of a film has all but the last minute."""
from __future__ import annotations

import asyncio
import time
from datetime import datetime
from typing import TYPE_CHECKING , Any

from app.core.db import Record , Store
from app.devices.driver import PLAYING
from app.models import history , utc_now

if TYPE_CHECKING:
	from app.devices.hub import Hub , Link

SAVE_SECONDS = 60
TOPIC = "history"


class Sitting:
	"""One title being played. entry_id and seconds belong to the writing
	thread once the first save has been handed in; before counts what an entry
	it goes on with already had."""

	def __init__( self , what: Record , total: int | None ) -> None:
		self.what , self.total = what , total
		self.started: datetime = utc_now()
		self.played = 0.0
		self.entry_id = ""
		self.before = 0
		self.forgotten = False

	def save( self , store: Store , device_id: str , device_name: str , ended: datetime , played: float , total: int | None ) -> None:
		if self.forgotten:
			return
		if self.entry_id:
			# Deleted by somebody while it was still playing: leave it so.
			self.forgotten = not history.extend( store , self.entry_id , ended , self.before + played , total )
			return
		earlier = history.recent( store , device_id , self.what , self.started )
		if earlier is not None:
			self.entry_id , self.before = earlier[ "id" ] , earlier[ "seconds" ]
			history.extend( store , self.entry_id , ended , self.before + played , total )
		elif played >= history.LEAST_SECONDS:
			self.entry_id = history.begin( store , device_id , device_name , self.what , self.started , ended , played , total )[ "id" ]


class Recorder:
	def __init__( self , hub: "Hub" , link: "Link" ) -> None:
		self.hub , self.link = hub , link
		self.sitting: Sitting | None = None
		self._since: float | None = None
		self._timer: asyncio.TimerHandle | None = None

	def heard( self ) -> None:
		"""The device says what it is playing, or that it stopped."""
		playing: dict[ str , Any ] | None = self.link.state[ "playing" ]
		if not self.hub.settings.get().history.enabled or not playing or not playing[ "title" ]:
			self.pause()
			return
		what = history.what_of( playing , self.link.state[ "app" ] )
		if self.sitting is None or not history.same( self.sitting.what , what ):
			if playing[ "state" ] != PLAYING:
				self.pause()
				return
			self.pause()
			self.sitting = Sitting( what , playing[ "total" ] )
		self.sitting.total = playing[ "total" ] or self.sitting.total
		if playing[ "state" ] == PLAYING:
			if self._since is None:
				self._since = time.monotonic()
				self._timer = asyncio.get_running_loop().call_later( SAVE_SECONDS , self._tick )
		else:
			self.pause()

	def _count( self ) -> None:
		if self.sitting is not None and self._since is not None:
			now = time.monotonic()
			self.sitting.played += now - self._since
			self._since = now

	def _tick( self ) -> None:
		self._count()
		self._save()
		self._timer = asyncio.get_running_loop().call_later( SAVE_SECONDS , self._tick )

	def pause( self ) -> None:
		"""Stop the clock and save. The sitting stays, for when it goes on."""
		if self._since is None:
			return
		self._count()
		self._since = None
		if self._timer is not None:
			self._timer.cancel()
			self._timer = None
		self._save()

	def _save( self ) -> None:
		sitting = self.sitting
		if sitting is None:
			return
		device_id , name , ended , played , total = self.link.id , self.link.name , utc_now() , sitting.played , sitting.total
		self.hub.later( lambda store: sitting.save( store , device_id , name , ended , played , total ) )
		self.hub.later( lambda _store: self.hub.tell( TOPIC ) )
