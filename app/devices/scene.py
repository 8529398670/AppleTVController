"""
Who is on the screen and which song plays, for what Apple's own player shows.

The TV sends it by itself over Companion to whoever registers for EVENT, which
pyatv never does. It is meant for the remote of an iPhone. One message has the
whole title: every person and song, and the times each of them is there.
"""

import json
import re
from typing import Any

from app.devices import up_next

EVENT , FIELD = "NowPlayingInfo" , "NowPlayingInfoKey"
TEXT_MAX = 200
MOST = 500
LINK = re.compile( r"https://(tv|music)\.apple\.com/[\x21-\x7e]{1,500}" )
# Two times this close are one: a cut to another camera and back.
GAP_SECONDS = 2.0


def _text( value: Any ) -> str:
	return value[ :TEXT_MAX ] if isinstance( value , str ) else ""


def _number( value: Any ) -> int | None:
	return int( value ) if isinstance( value , ( int , float ) ) and not isinstance( value , bool ) else None


def _times( frames: Any ) -> dict[ str , list[ list[ float ] ] ]:
	"""From milliseconds in the film to seconds, by person or song."""
	found: dict[ str , list[ list[ float ] ] ] = {}
	for frame in sorted( frames , key=lambda each: each[ "start" ] ):
		start , end = frame[ "start" ] / 1000 , frame[ "end" ] / 1000
		for key in frame[ "entities" ]:
			times = found.setdefault( key , [] )
			if times and start - times[ -1 ][ 1 ] <= GAP_SECONDS:
				times[ -1 ][ 1 ] = max( times[ -1 ][ 1 ] , end )
			elif len( times ) < MOST:
				times.append( [ start , end ] )
	return found


def _heard( audio: Any , language: str ) -> Any:
	"""The songs' times can differ by the language it is heard in."""
	each = audio[ "framesByLocales" ]
	for wanted in ( language , language.partition( "-" )[ 0 ] , "en" ):
		for one in each:
			if wanted and wanted in one[ "locales" ]:
				return one[ "frames" ]
	return each[ 0 ][ "frames" ] if each else []


def _entry( key: str , entity: Any , times: list[ list[ float ] ] ) -> dict[ str , Any ]:
	about = entity.get( "mediaApiData" ) or {}
	song = entity.get( "type" ) == "Song"
	identifier = _text( entity.get( "id" ) ) or key
	link = about.get( "url" ) if song else entity.get( "url" )
	picture = ( about.get( "artwork" ) if song else entity.get( "image" ) ) or {}
	return {
		"id": identifier ,
		"name": _text( about.get( "name" ) if song else entity.get( "title" ) ) ,
		# Who sings it, or who they play.
		"detail": _text( about.get( "artistName" ) if song else entity.get( "subtitle" ) ) ,
		"link": link if isinstance( link , str ) and LINK.fullmatch( link ) else "" ,
		"picture": up_next.remember( identifier , picture.get( "url" ) ) ,
		"times": times ,
	}


def _metadata( info: dict[ str , Any ] ) -> dict[ str , Any ]:
	found = info.get( "metadata" )
	return found if isinstance( found , dict ) else {}


def title_of( info: dict[ str , Any ] ) -> str | None:
	"""What a message is about: None when it does not say, and empty when
	nothing plays."""
	metadata = _metadata( info )
	if not metadata:
		return None
	return _text( metadata.get( "canonicalID" ) ) or _text( metadata.get( "title" ) )


def read( info: dict[ str , Any ] ) -> dict[ str , Any ] | None:
	"""The people and songs of a title, from an unpacked message. None when it
	has none or cannot be read."""
	raw , metadata = info.get( "rawTimedMetadata" ) , _metadata( info )
	if isinstance( raw , dict ):
		raw = raw.get( "NS.data" )
	if not isinstance( raw , bytes ):
		return None
	try:
		timed = json.loads( raw )[ "data" ][ "timedMetadata" ]
		occurrences = timed.get( "occurrences" ) or {}
		seen = _times( ( occurrences.get( "video" ) or {} ).get( "frames" ) or [] )
		heard = _times( _heard( occurrences[ "audio" ] , _text( metadata.get( "audioLanguage" ) ) ) ) if occurrences.get( "audio" ) else {}
		people , songs = [] , []
		for key , entity in timed[ "entities" ].items():
			into , times = ( songs , heard ) if entity.get( "type" ) == "Song" else ( people , seen )
			if entity.get( "type" ) in ( "Song" , "Person" ) and times.get( key ):
				into.append( _entry( key , entity , times[ key ] ) )
	except Exception:  # noqa: BLE001 -- from the device: not readable is not known
		return None
	for rows in ( people , songs ):
		rows.sort( key=lambda each: each[ "times" ][ 0 ][ 0 ] )
		del rows[ MOST: ]
	if not people and not songs:
		return None
	return {
		"title": _text( metadata.get( "title" ) ) , "episode_title": _text( metadata.get( "episodeTitle" ) ) ,
		"season": _number( metadata.get( "seasonNumber" ) ) , "episode": _number( metadata.get( "episodeNumber" ) ) ,
		"people": people , "songs": songs ,
	}
