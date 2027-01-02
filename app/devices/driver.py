"""What any kind of device offers the rest of the app. A new kind (a TV, a
lamp) is a Driver and a Connection of its own, listed in hub.DRIVERS; nothing
outside this folder knows which library talks to what."""
from __future__ import annotations

from abc import ABC , abstractmethod
from dataclasses import dataclass , field
from typing import Any , Callable

KIND_APPLE_TV = "apple_tv"
KIND_HOMEPOD = "homepod"

# What a device is doing, whatever its own words for it are.
PLAYING = "playing"
PAUSED = "paused"
IDLE = "idle"


class DeviceError( Exception ):
	"""Something a device could not do, worded for whoever asked."""


class NotConnectedError( DeviceError ):
	def __init__( self , message: str = "the device is not connected right now" ) -> None:
		super().__init__( message )


class NeedsPairingError( DeviceError ):
	"""The device wants a PIN first, or no longer accepts the one it was given."""

	def __init__( self , message: str = "the device has to be paired first" ) -> None:
		super().__init__( message )


class NotSupportedError( DeviceError ):
	def __init__( self , message: str = "the device cannot do that right now" ) -> None:
		super().__init__( message )


class PairingError( DeviceError ):
	pass


@dataclass
class Found:
	"""A device heard on the network. A stereo pair of speakers is two of
	these with one group_id, and the one with leader set speaks for both."""

	id: str
	name: str
	address: str
	model: str
	kind: str
	group_id: str = ""
	group_name: str = ""
	leader: bool = True
	# What it calls itself in a device's list of outputs.
	output_id: str = ""
	# Shared by everything that plays the same sound together right now.
	playing_with: str = ""
	present: bool = True


@dataclass
class Target:
	"""What a driver needs to connect: an address and the pairing keys, by
	protocol."""

	address: str
	kind: str
	identifier: str = ""
	credentials: dict[ str , str ] = field( default_factory=dict )


def blank_state() -> dict[ str , Any ]:
	"""What is known about a device nobody has heard from yet. None means not
	known, never off or zero."""
	return {
		"power": None ,
		"volume": None ,
		"outputs": [] ,
		"playing": None ,
		"app": None ,
		# The app on the screen, which need not be the one that plays.
		"front": "" ,
		# Changes with the title whose people and songs are known.
		"scene": "" ,
		"typing": False ,
		"can": [] ,
	}


# Hears the parts of the state that changed.
Changed = Callable[ [ dict[ str , Any ] ] , None ]
# Hears that the connection ended, and why ("" when the device said goodbye).
Lost = Callable[ [ str ] , None ]


class Connection( ABC ):
	"""One open connection. Every method but state runs on the event loop and
	raises a DeviceError for anything the device would not do."""

	# What the device is, in its own words, learned on connecting.
	info: dict[ str , str ]

	@abstractmethod
	def state( self ) -> dict[ str , Any ]:
		"""Everything known right now, in blank_state's shape."""

	@abstractmethod
	async def press( self , button: str , action: str ) -> None: ...

	@abstractmethod
	async def set_volume( self , level: float ) -> None: ...

	@abstractmethod
	async def set_outputs( self , ids: list[ str ] ) -> None:
		"""Play through these and nothing else, by their output ids."""

	@abstractmethod
	async def set_power( self , on: bool ) -> None: ...

	@abstractmethod
	async def seek( self , position: int ) -> None: ...

	@abstractmethod
	async def set_shuffle( self , on: bool ) -> None: ...

	def scene( self ) -> dict[ str , Any ] | None:
		"""The people and songs of what plays, and when each is there."""
		return None

	async def sounds( self ) -> list[ dict[ str , Any ] ]:
		"""The languages what plays can be heard in."""
		raise NotSupportedError()

	async def set_sound( self , _sound: str ) -> None:
		"""Hear what plays in one of them."""
		raise NotSupportedError()

	async def scan( self , _speed: int ) -> None:
		"""Fast forward, or backward below 0. 1 plays on."""
		raise NotSupportedError()

	async def captions( self ) -> str:
		"""Whether captions show: on, off or auto."""
		raise NotSupportedError()

	async def set_captions( self , setting: str ) -> None:
		raise NotSupportedError()

	async def set_reduce_loud_sounds( self , on: bool ) -> None:
		raise NotSupportedError()

	async def set_appearance( self , light: bool ) -> None:
		"""Light or dark, for the whole device."""
		raise NotSupportedError()

	async def fade_out( self ) -> None:
		"""Fade the sound of what plays and pause it. Returns once it is done."""
		raise NotSupportedError()

	async def set_noise_control( self , mode: str ) -> None:
		"""For the headphones connected to it."""
		raise NotSupportedError()

	async def ask_siri( self , packets: list[ bytes ] , text: str = "" ) -> None:
		"""Say this sound to its Siri, in the packets app/devices/siri.py makes, or
		type the text when that is how it is asked."""
		raise NotSupportedError()

	@abstractmethod
	async def apps( self ) -> list[ dict[ str , str ] ]: ...

	@abstractmethod
	async def launch( self , app: str ) -> None: ...

	async def watch_front( self ) -> None:
		"""Hear from now on which app is in front."""
		raise NotSupportedError()

	def front( self ) -> str:
		"""The app in front, or empty until one came there since watch_front."""
		return ""

	def has_player( self , _app: str ) -> bool:
		"""Whether that app has told the device of something it plays or could."""
		return False

	async def close_all( self ) -> None:
		"""Close every app on it."""
		raise NotSupportedError()

	async def close_front( self ) -> None:
		"""Close the app in front, for one that has to start from its beginning."""
		raise NotSupportedError()

	@abstractmethod
	async def text( self ) -> str: ...

	@abstractmethod
	async def write_text( self , text: str , mode: str ) -> None: ...

	@abstractmethod
	async def queue( self , count: int ) -> list[ dict[ str , str ] ]:
		"""The next songs, each with title, artist and album. Empty when the
		app has no queue or the device does not share it."""

	async def up_next( self , after: str ) -> tuple[ list[ dict[ str , Any ] ] , str ]:
		"""One page of the Up Next list, and what to ask for the page after it
		with: empty on the last one."""
		raise NotSupportedError()

	@abstractmethod
	async def artwork( self ) -> tuple[ bytes , str ] | None: ...

	@abstractmethod
	async def close( self ) -> None: ...


class Pairing( ABC ):
	"""One pairing under way: the device is showing a PIN."""

	@abstractmethod
	async def finish( self , pin: str ) -> str:
		"""The key the device gave, or a PairingError."""

	@abstractmethod
	async def close( self ) -> None: ...


class Driver( ABC ):
	kinds: tuple[ str , ... ]

	@abstractmethod
	async def connect( self , target: Target , changed: Changed , lost: Lost ) -> Connection: ...

	@abstractmethod
	async def pair( self , target: Target , protocol: str ) -> Pairing: ...

	@abstractmethod
	async def identify( self , address: str ) -> Found | None:
		"""Ask one address what it is, for a network where nothing can be
		heard announcing itself."""

	@abstractmethod
	def protocols( self , kind: str ) -> tuple[ str , ... ]:
		"""The protocols a device of this kind is paired for, the one it
		cannot do without first. None for a device that asks for no PIN."""
