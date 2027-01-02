"""Speaking to the Siri of an Apple TV.

The TV takes a microphone over MRP, which pyatv has the messages for and never
sends: see "Siri" in NOTES.md. Its microphone button makes it say that it is
recording, and it then wants Opus: plain samples make it hang up.

What is typed is spoken by espeak-ng, and libopus is called directly: both are
in the image, and there is no Python package to keep up with for either.
"""
from __future__ import annotations

import array
import ctypes
import plistlib
import subprocess
from functools import cache
from typing import Any

from pyatv.protocols.mrp import messages , protobuf

from app.devices.driver import NotSupportedError

RATE = 16000
# 20 ms to a packet, as Apple's own remote has it.
FRAME = 320
FRAME_SECONDS = FRAME / RATE
FRAME_BYTES = FRAME * 2
BITRATE = 24000
# The TV stops listening by itself around here.
SECONDS_MAX = 15
SPEAK_SECONDS = 10
WORDS_A_MINUTE = 150
# What one may ask at once, typed.
TEXT_MAX = 200
# Left alone, it speaks British English.
VOICE = "en-us"
# Silence around the words, so that the first and the last are heard whole.
BEFORE_SECONDS , AFTER_SECONDS = 0.3 , 0.6

_VOIP = 2048
_SET_BITRATE = 4002
_PACKET_MAX = 1500
_LIBRARIES = ( "libopus.so.0" , "libopus.0.dylib" , "/opt/homebrew/lib/libopus.0.dylib" , "/usr/local/lib/libopus.0.dylib" )

FORMAT = plistlib.dumps( {
	"AVFormatIDKey": int.from_bytes( b"opus" ) ,
	"AVSampleRateKey": float( RATE ) ,
	"AVNumberOfChannelsKey": 1 ,
	"AVFramesPerPacketKey": FRAME ,
	"AVEncoderBitRateKey": BITRATE ,
} , fmt=plistlib.FMT_BINARY )


def speak( text: str ) -> bytes:
	"""The words as sound: 16-bit mono samples at RATE."""
	try:
		# Through stdin: words that begin with a dash are not an option.
		done = subprocess.run( [ "espeak-ng" , "-v" , VOICE , "-s" , str( WORDS_A_MINUTE ) , "--stdin" , "--stdout" ] , input=text.encode() , capture_output=True , timeout=SPEAK_SECONDS , check=True )
	except ( OSError , subprocess.SubprocessError ):
		raise NotSupportedError( "the server could not turn the words into speech" ) from None
	# Written to a pipe, its WAV header has no true length: the samples are
	# what follows the word data and 4 bytes.
	header , _ , rest = done.stdout.partition( b"data" )
	rate = int.from_bytes( header[ 24:28 ] , "little" )
	if not rate:
		raise NotSupportedError( "the server could not turn the words into speech" )
	samples = array.array( "h" , rest[ 4: ][ : ( len( rest ) - 4 ) // 2 * 2 ] )
	return b"\0\0" * int( RATE * BEFORE_SECONDS ) + _at_rate( samples , rate ).tobytes() + b"\0\0" * int( RATE * AFTER_SECONDS )


def _at_rate( samples: array.array[ int ] , rate: int ) -> array.array[ int ]:
	step = rate / RATE
	out = array.array( "h" )
	for number in range( int( ( len( samples ) - 1 ) / step ) ):
		place = number * step
		left = int( place )
		out.append( int( samples[ left ] + ( samples[ left + 1 ] - samples[ left ] ) * ( place - left ) ) )
	return out


@cache
def _opus() -> Any:
	for name in _LIBRARIES:
		try:
			found = ctypes.CDLL( name )
		except OSError:
			continue
		found.opus_encoder_create.restype = ctypes.c_void_p
		found.opus_encoder_create.argtypes = [ ctypes.c_int32 , ctypes.c_int , ctypes.c_int , ctypes.POINTER( ctypes.c_int ) ]
		found.opus_encode.argtypes = [ ctypes.c_void_p , ctypes.c_char_p , ctypes.c_int , ctypes.c_char_p , ctypes.c_int32 ]
		found.opus_encoder_destroy.argtypes = [ ctypes.c_void_p ]
		found.opus_encoder_destroy.restype = None
		return found
	raise NotSupportedError( "the server has no Opus library" )


def encode( samples: bytes ) -> list[ bytes ]:
	opus = _opus()
	wrong = ctypes.c_int( 0 )
	encoder = opus.opus_encoder_create( RATE , 1 , _VOIP , ctypes.byref( wrong ) )
	if not encoder or wrong.value:
		raise NotSupportedError( "the server could not encode the sound" )
	try:
		# Its last argument is read as one of a variable number, which has a
		# calling convention of its own on some machines.
		opus.opus_encoder_ctl( ctypes.c_void_p( encoder ) , _SET_BITRATE , ctypes.c_int32( BITRATE ) )
		packets = []
		room = ctypes.create_string_buffer( _PACKET_MAX )
		for start in range( 0 , len( samples ) , FRAME_BYTES ):
			frame = samples[ start:start + FRAME_BYTES ].ljust( FRAME_BYTES , b"\0" )
			size = opus.opus_encode( encoder , frame , FRAME , room , _PACKET_MAX )
			if size < 0:
				raise NotSupportedError( "the server could not encode the sound" )
			packets.append( room.raw[ :size ] )
		return packets
	finally:
		opus.opus_encoder_destroy( encoder )


def microphone() -> Any:
	"""Offers the TV a microphone with this sound."""
	made = messages.create( protobuf.REGISTER_VOICE_INPUT_DEVICE_MESSAGE )
	described = protobuf.extract_inner( made ).deviceDescriptor
	described.defaultFormat.formatSettingsPlistData = FORMAT
	described.supportedFormats.add().formatSettingsPlistData = FORMAT
	return made


def sound( packet: bytes , number: int ) -> Any:
	made = messages.create( protobuf.SEND_VOICE_INPUT_MESSAGE )
	block = protobuf.extract_inner( made ).dataBlock
	buffer = block.buffer
	buffer.formatSettings.formatSettingsPlistData = FORMAT
	buffer.packetCapacity = buffer.packetCount = 1
	buffer.maximumPacketSize = len( packet )
	buffer.contents = packet
	described = buffer.packetDescriptions.add()
	described.startOffset = described.variableFramesInPacket = 0
	described.dataByteSize = len( packet )
	block.time.timestamp , block.time.sampleRate = number * FRAME , RATE
	block.gain = 1.0
	return made
