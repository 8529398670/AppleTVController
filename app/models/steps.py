"""Steps: what scenes, schedules and automations do, one after the other.

A step names its device, or leaves it out to mean the one the scene was run on
or the one that set the automation off. What each type carries:

	press    button, and action (tap, double, hold)
	app      app: an app's id, or a link one opens
	volume   level, 0 to 100, and fade: seconds to get there
	speakers speakers: what an Apple TV plays through
	power    on
	appearance mode: light or dark, for an Apple TV
	siri     text: what to ask the Siri of an Apple TV
	wait     seconds
	scene    scene_id: another scene's steps (not inside a scene)
	webhook  message: sent as the automation.fired event
"""
from __future__ import annotations

from typing import Any

from app.core.db import BUCKET_DEVICES , BUCKET_SCENES , Store
from app.devices import apple , siri
from app.models import house
from app.models.devices import clean_app
from app.models.house import HouseError

MAX_STEPS = 30
MAX_WAIT_SECONDS = 120
MESSAGE_MAX = 200
MAX_FADE_SECONDS = 60
MAX_SPEAKERS = 16
TYPES = ( "press" , "app" , "volume" , "speakers" , "power" , "appearance" , "siri" , "wait" , "scene" , "webhook" )
APPEARANCES = ( "light" , "dark" )
Step = dict[ str , Any ]


def _need( step: Step , field: str , kind: type | tuple[ type , ... ] , where: str ) -> Any:
	value = step.get( field )
	if value is None or not isinstance( value , kind ) or ( isinstance( value , bool ) and kind is not bool ):
		raise HouseError( f"{where}: {field} is missing" )
	return value


def check( store: Store , steps: list[ Step ] , scenes: bool ) -> list[ Step ]:
	"""The steps as they are stored: only the fields their type has. scenes is
	whether a step may run a scene, which a scene's own may not, so that no
	scene can end up running itself."""
	if not 1 <= len( steps ) <= MAX_STEPS:
		raise HouseError( f"there must be 1 to {MAX_STEPS} steps" )
	devices = { each[ "id" ] for each in house.listed( store , BUCKET_DEVICES ) }
	cleaned: list[ Step ] = []
	waited = 0.0
	for number , step in enumerate( steps , 1 ):
		where , kind = f"step {number}" , step.get( "type" )
		kept: Step = { "type": kind }
		if kind == "press":
			kept[ "button" ] = _need( step , "button" , str , where )
			kept[ "action" ] = step.get( "action" ) or "tap"
			if kept[ "button" ] not in apple.BUTTONS or kept[ "action" ] not in apple.ACTIONS:
				raise HouseError( f"{where}: no such button" )
			if kept[ "action" ] != "tap" and kept[ "button" ] not in apple.HOLDABLE:
				raise HouseError( f"{where}: that button can only be pressed once" )
		elif kind == "app":
			kept[ "app" ] = clean_app( _need( step , "app" , str , where ) )
		elif kind == "volume":
			kept[ "level" ] = _need( step , "level" , ( int , float ) , where )
			if not 0 <= kept[ "level" ] <= 100:
				raise HouseError( f"{where}: level must be 0 to 100" )
			if step.get( "fade" ):
				kept[ "fade" ] = _need( step , "fade" , ( int , float ) , where )
				if not 0 < kept[ "fade" ] <= MAX_FADE_SECONDS:
					raise HouseError( f"{where}: fade must be at most {MAX_FADE_SECONDS} seconds" )
		elif kind == "speakers":
			wanted = _need( step , "speakers" , list , where )
			if not 1 <= len( wanted ) <= MAX_SPEAKERS or not all( isinstance( each , str ) and 0 < len( each ) <= 100 for each in wanted ):
				raise HouseError( f"{where}: choose 1 to {MAX_SPEAKERS} speakers" )
			kept[ "speakers" ] = list( wanted )
		elif kind == "power":
			kept[ "on" ] = _need( step , "on" , bool , where )
		elif kind == "appearance":
			kept[ "mode" ] = _need( step , "mode" , str , where )
			if kept[ "mode" ] not in APPEARANCES:
				raise HouseError( f"{where}: mode must be light or dark" )
		elif kind == "siri":
			kept[ "text" ] = " ".join( _need( step , "text" , str , where ).split() )
			if not 1 <= len( kept[ "text" ] ) <= siri.TEXT_MAX:
				raise HouseError( f"{where}: text must be 1 to {siri.TEXT_MAX} characters" )
		elif kind == "wait":
			kept[ "seconds" ] = _need( step , "seconds" , ( int , float ) , where )
			if not 0 < kept[ "seconds" ] <= MAX_WAIT_SECONDS:
				raise HouseError( f"{where}: seconds must be more than 0 and at most {MAX_WAIT_SECONDS}" )
			waited += kept[ "seconds" ]
		elif kind == "scene" and scenes:
			kept[ "scene_id" ] = _need( step , "scene_id" , str , where )
			if house.get( store , BUCKET_SCENES , kept[ "scene_id" ] ) is None:
				raise HouseError( f"{where}: no such scene" )
		elif kind == "webhook" and scenes:
			kept[ "message" ] = " ".join( str( step.get( "message" ) or "" ).split() )[ :MESSAGE_MAX ]
		else:
			raise HouseError( f"{where}: a {kind} step cannot be used here" )
		if step.get( "device_id" ) and kind not in ( "wait" , "webhook" ):
			if step[ "device_id" ] not in devices:
				raise HouseError( f"{where}: no such device" )
			kept[ "device_id" ] = step[ "device_id" ]
		cleaned.append( kept )
	if waited > MAX_WAIT_SECONDS:
		raise HouseError( f"the waits add up to more than {MAX_WAIT_SECONDS} seconds" )
	return cleaned
