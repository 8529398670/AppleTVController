"""What a song is played from: its playlist, album or station, and its place in
the queue. Apple sends both beside the song, as archived dictionaries that
pyatv hands over unread."""
from __future__ import annotations

import plistlib
from typing import Any

PREFIX = "kMRMediaRemoteNowPlaying"
TYPE = PREFIX + "CollectionInfoKeyCollectionType"
TITLE = PREFIX + "CollectionInfoKeyTitle"
TYPE_PREFIX = PREFIX + "CollectionInfoCollectionType"
INDEX = PREFIX + "InfoQueueIndex"
TOTAL = PREFIX + "InfoTotalQueueCount"
KINDS = { "playlist": "playlist" , "album": "album" , "station": "station" , "radio": "station" , "radiostation": "station" , "artist": "artist" }
TITLE_MAX = 200

NOTHING: dict[ str , Any ] = { "collection": "" , "collection_kind": "" , "queue_index": None , "queue_total": None }


def unarchive( raw: bytes ) -> dict[ str , Any ]:
	"""The plain values at the top of an NSKeyedArchiver dictionary. What is
	nested is left out, and anything unreadable is an empty one."""
	try:
		archive = plistlib.loads( raw )
		objects = archive[ "$objects" ]
		root = objects[ archive[ "$top" ][ "root" ].data ]
		pairs = [ ( objects[ key.data ] , objects[ value.data ] ) for key , value in zip( root[ "NS.keys" ] , root[ "NS.objects" ] , strict=True ) ]
	except Exception:  # noqa: BLE001 -- from the device: not readable is not known
		return {}
	found: dict[ str , Any ] = {}
	for key , value in pairs:
		if isinstance( value , dict ):
			value = value.get( "NS.string" )
		if isinstance( key , str ) and isinstance( value , ( str , int , float ) ):
			found[ key ] = value
	return found


def read( metadata: Any ) -> dict[ str , Any ]:
	"""From a pyatv ContentItemMetadata, or None."""
	if metadata is None:
		return dict( NOTHING )
	source = unarchive( metadata.collectionInfoData ) if metadata.collectionInfoData else {}
	place = unarchive( metadata.nowPlayingInfoData ) if metadata.nowPlayingInfoData else {}
	kind = str( source.get( TYPE , "" ) ).removeprefix( TYPE_PREFIX ).lower()
	index , total = place.get( INDEX ) , place.get( TOTAL )
	known = isinstance( index , int ) and isinstance( total , int ) and 0 <= index < total
	return {
		"collection": str( source.get( TITLE , "" ) )[ :TITLE_MAX ] ,
		"collection_kind": KINDS.get( kind , "" ) ,
		"queue_index": index if known else None ,
		"queue_total": total if known else None ,
	}
