"""The noise control of AirPods that an Apple TV plays through.

Apple's SetListeningMode message, which pyatv has no name for: see "MRP messages
pyatv never sends" in NOTES.md. The TV never says which mode is on.
"""
from __future__ import annotations

import re
import uuid
from typing import Any

from pyatv.protocols.mrp import protobuf

MESSAGE_TYPE = 110
MESSAGE_FIELD = 92
PREFIX = "AVOutputDeviceBluetoothListeningMode"
MODES = {
	"noise_cancellation": "ActiveNoiseCancellation" ,
	"transparency": "AudioTransparency" ,
	"automatic": "Automatic" ,
	"off": "Normal" ,
}
# Headphones go by their Bluetooth address, and speakers on the network by a UUID.
_BLUETOOTH = re.compile( r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}" , re.IGNORECASE )


def headphones( outputs: list[ dict[ str , str ] ] ) -> list[ str ]:
	return [ each[ "id" ] for each in outputs if _BLUETOOTH.fullmatch( each[ "id" ] or "" ) ]


def message( mode: str , output: str ) -> Any:
	"""Written by hand, as pyatv's protobuf refuses a type it does not know."""
	inner = _field( 1 , ( PREFIX + MODES[ mode ] ).encode() ) + _field( 2 , output.encode() )
	made = protobuf.ProtocolMessage.FromString( _number( 1 << 3 ) + _number( MESSAGE_TYPE ) + _field( MESSAGE_FIELD , inner ) )
	made.uniqueIdentifier = str( uuid.uuid4() ).upper()
	return made


def _number( value: int ) -> bytes:
	out = b""
	while value > 127:
		out , value = out + bytes( [ value & 127 | 128 ] ) , value >> 7
	return out + bytes( [ value ] )


def _field( number: int , data: bytes ) -> bytes:
	return _number( number << 3 | 2 ) + _number( len( data ) ) + data
