"""Which captions the film that plays shows: choosing one of its tracks.

The TV's own caption setting does not reach a player that has started, so its
track is chosen as well. MRP has commands for it that pyatv never sends, and
they want the track the way Apple's MediaRemote archives it: the plain protobuf
bytes are refused. See "Captions" in NOTES.md."""
from __future__ import annotations

import hashlib
import plistlib
from typing import Any , Sequence

from pyatv.protocols.mrp import protobuf

# A track's type: 0 is sound.
LEGIBLE = 1
SOUND = 0
# The tag of the choice that leaves it to the TV.
AUTOMATIC = "__AUTO__"
SPOKEN = "public.accessibility.transcribes-spoken-dialog"
FORCED = "public.subtitles.forced-only"


def automatic() -> Any:
	return protobuf.LanguageOption( type=LEGIBLE , languageTag=AUTOMATIC )


def showing( current: Sequence[ Any ] ) -> Any | None:
	"""The captions chosen now, or None when there are none or the TV decides."""
	return next( ( each for each in current if each.type == LEGIBLE and each.languageTag != AUTOMATIC ) , None )


def name( track: Any ) -> str:
	"""An id for a track of a film. Two can share a language, and its own
	identifier is often empty."""
	return hashlib.sha256( track.SerializeToString() ).hexdigest()[ :16 ]


def sounds( groups: Sequence[ Any ] ) -> list[ Any ]:
	"""The languages it can be heard in, described ones among them."""
	return [ each for group in groups for each in group.languageOptions if each.type == SOUND and each.languageTag != AUTOMATIC ]


def best( groups: Sequence[ Any ] , current: Sequence[ Any ] ) -> Any | None:
	"""The captions to turn on: those for the hard of hearing first, and in the
	language that is heard. Forced ones are only for the odd foreign line."""
	heard = next( ( each.languageTag for each in current if each.type != LEGIBLE ) , "" ).partition( "-" )[ 0 ]
	tracks = [ each for group in groups for each in group.languageOptions if each.type == LEGIBLE and FORCED not in each.characteristics ]

	def rank( track: Any ) -> tuple[ bool , bool ]:
		language = track.languageTag.partition( "-" )[ 0 ]
		return ( bool( heard and language and language != heard ) , SPOKEN not in track.characteristics )

	return min( tracks , key=rank , default=None )


def archive( track: Any ) -> bytes:
	"""The track as MRLanguageOptionCreateExternalRepresentation writes it: an
	NSKeyedArchiver archive of an MRLanguageOption."""
	objects: list[ Any ] = [ "$null" ]

	def add( value: Any ) -> plistlib.UID:
		objects.append( value )
		return plistlib.UID( len( objects ) - 1 )

	def kind( *names: str ) -> plistlib.UID:
		return add( { "$classes": list( names ) , "$classname": names[ 0 ] } )

	def text( value: str ) -> plistlib.UID:
		return add( value ) if value else plistlib.UID( 0 )

	root: dict[ str , Any ] = {}
	top = add( root )
	root.update( {
		"$class": kind( "MRLanguageOption" , "NSObject" ) ,
		# The capital K is Apple's.
		"KMRLanguageOptionCharacteristics": add( { "$class": kind( "NSArray" , "NSObject" ) , "NS.objects": [ add( each ) for each in track.characteristics ] } ) ,
		"kMRLanguageOptionDisplayName": text( track.displayName ) ,
		"kMRLanguageOptionIdentifier": text( track.identifier ) ,
		"kMRLanguageOptionLanguageTag": text( track.languageTag ) ,
		"kMRLanguageOptionType": track.type ,
		"protobuf": add( {
			"$class": kind( "_MRLanguageOptionProtobuf" , "PBCodable" , "NSObject" ) ,
			"data": add( { "$class": kind( "NSMutableData" , "NSData" , "NSObject" ) , "NS.data": track.SerializeToString() } ) ,
		} ) ,
	} )
	return plistlib.dumps( { "$archiver": "NSKeyedArchiver" , "$objects": objects , "$top": { "root": top } , "$version": 100000 } , fmt=plistlib.FMT_BINARY )
