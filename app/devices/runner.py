"""Carries out steps: a scene, a schedule or an automation at work.

A step that fails ends the run, since the ones after it were meant to come
after it. Two runs on one device wait their turn, so their buttons never mix."""
from __future__ import annotations

import asyncio
from contextlib import suppress
from typing import TYPE_CHECKING , Any

from app.core.db import BUCKET_SCENES
from app.devices import siri , spotify , tcm , twitch
from app.devices.driver import IDLE , PLAYING , DeviceError , NotConnectedError , NotSupportedError
from app.models import automations , house
from app.models import headphones as models
from app.models import webhooks as webhook_models
from app.models.steps import Step

if TYPE_CHECKING:
	from app.devices.hub import Hub , Link

OK = "ok"
# A step right after switching on, or after headphones arrive, comes before
# the device says it can: it is given this long.
READY_SECONDS = 8.0
STEP_SECONDS = 15
GAP_SECONDS = 0.25
# Siri answers on the screen first, and a press meanwhile goes to that answer.
SIRI_ANSWER_SECONDS = 5

# What each step is going to be heard doing (Link.expect).
ECHOES: dict[ str , tuple[ str , ... ] ] = {
	"app": ( automations.APP_OPENED , automations.APP_FRONT , automations.STARTED , automations.PAUSED , automations.STOPPED , automations.POWER_ON ) ,
	"power": ( automations.POWER_ON , automations.POWER_OFF , automations.PAUSED , automations.STOPPED , automations.APP_OPENED , automations.APP_FRONT ) ,
	"press": ( automations.STARTED , automations.PAUSED , automations.STOPPED , automations.APP_OPENED , automations.APP_FRONT , automations.POWER_ON ) ,
	"siri": ( automations.APP_OPENED , automations.APP_FRONT , automations.STARTED , automations.PAUSED , automations.STOPPED , automations.POWER_ON , automations.POWER_OFF ) ,
}

_turns: dict[ str , asyncio.Lock ] = {}


async def _ready( link: "Link" , ability: str ) -> None:
	"""Wait for a device to be there and able to."""
	loop = asyncio.get_running_loop()
	until = loop.time() + READY_SECONDS
	while link.connection is None or ability not in link.state[ "can" ]:
		if loop.time() > until:
			raise NotConnectedError() if link.connection is None else NotSupportedError()
		await asyncio.sleep( 0.2 )


def _seconds( step: Step ) -> float:
	if step[ "type" ] == "app" and twitch.channel( step[ "app" ] ):
		return READY_SECONDS + twitch.WATCH_SECONDS
	if step[ "type" ] == "app" and spotify.item( step[ "app" ] ):
		return READY_SECONDS + spotify.WATCH_SECONDS
	if step[ "type" ] == "app" and tcm.film_id( step[ "app" ] ):
		return READY_SECONDS + tcm.WATCH_SECONDS
	if step[ "type" ] == "siri":
		return READY_SECONDS + STEP_SECONDS + siri.SECONDS_MAX + SIRI_ANSWER_SECONDS
	return STEP_SECONDS + step.get( "fade" , 0 )


async def _step( hub: "Hub" , link: "Link" , step: Step ) -> None:
	kind = step[ "type" ]
	link.expect( *ECHOES.get( kind , () ) )
	if kind == "press":
		# Pausing what does not play, or playing what does, is already done.
		doing = ( link.state[ "playing" ] or {} ).get( "state" , IDLE )
		if link.connection is not None and ( ( step[ "button" ] in ( "pause" , "stop" ) and doing != PLAYING ) or ( step[ "button" ] == "play" and doing == PLAYING ) ):
			return
		await _ready( link , step[ "button" ] )
		link.touched()
		await hub.connection( link.id ).press( step[ "button" ] , step[ "action" ] )
	elif kind == "volume":
		await _ready( link , "set_volume" )
		await link.set_volume( step[ "level" ] , step.get( "fade" , 0 ) )
	elif kind == "speakers":
		await _ready( link , "speakers" )
		if link.worn() or any( models.ADDRESS.fullmatch( each.upper() ) for each in step[ "speakers" ] ):
			link.expect( automations.HEADPHONES_ON , automations.HEADPHONES_OFF )
		await link.set_speakers( step[ "speakers" ] , by_hand=False )
	elif kind == "app":
		await _ready( link , "launch" )
		if twitch.channel( step[ "app" ] ) or spotify.item( step[ "app" ] ) or tcm.film_id( step[ "app" ] ):
			await link.launch( step[ "app" ] , [] )
		else:
			await link.open( step[ "app" ] )
	elif kind == "power":
		if link.state[ "power" ] is step[ "on" ]:
			return
		await _ready( link , "turn_on" if step[ "on" ] else "turn_off" )
		link.touched()
		if step.get( "soft" ) and ( link.state[ "playing" ] or {} ).get( "state" ) == PLAYING:
			# It is switched off all the same when it will not fade.
			with suppress( DeviceError ):
				await hub.connection( link.id ).fade_out()
		await hub.connection( link.id ).set_power( step[ "on" ] )
	elif kind == "appearance":
		await _ready( link , "appearance" )
		await hub.connection( link.id ).set_appearance( step[ "mode" ] == "light" )
	elif kind == "siri":
		await _ready( link , "siri" )
		packets = await asyncio.to_thread( lambda: siri.encode( siri.speak( step[ "text" ] )[ :siri.RATE * 2 * siri.SECONDS_MAX ] ) )
		# Making the sound took a moment too.
		link.expect( *ECHOES[ kind ] )
		await hub.connection( link.id ).ask_siri( packets , step[ "text" ] )
		await asyncio.sleep( SIRI_ANSWER_SECONDS )


async def _flatten( hub: "Hub" , steps: list[ Step ] , device_id: str ) -> list[ Step ]:
	"""The steps with each scene's own put in its place, each with its device."""
	flat: list[ Step ] = []
	for step in steps:
		target = step.get( "device_id" ) or device_id
		if step[ "type" ] == "scene":
			scene_id = step[ "scene_id" ]
			scene = await hub.read( lambda store , wanted=scene_id: house.get( store , BUCKET_SCENES , wanted ) )
			if scene is None:
				raise DeviceError( "its scene has been deleted" )
			flat += [ { ** each , "device_id": each.get( "device_id" ) or target or scene.get( "device_id" ) or "" } for each in scene[ "steps" ] ]
		else:
			flat.append( { ** step , "device_id": target } )
	return flat


async def run( hub: "Hub" , name: str , steps: list[ Step ] , device_id: str = "" ) -> str:
	"""OK, or what went wrong, for the record's last_result."""
	number = 0
	try:
		flat = await _flatten( hub , steps , device_id )
		involved = sorted( { step[ "device_id" ] for step in flat if step[ "device_id" ] and step[ "type" ] != "webhook" } )
		locks = [ _turns.setdefault( each , asyncio.Lock() ) for each in involved ]
		for lock in locks:
			await lock.acquire()
		try:
			for number , step in enumerate( flat , 1 ):
				if step[ "type" ] == "wait":
					await asyncio.sleep( step[ "seconds" ] )
				elif step[ "type" ] == "webhook":
					link = hub.links.get( step[ "device_id" ] )
					data: dict[ str , Any ] = { "name": name , "message": step[ "message" ] , "device_id": step[ "device_id" ] , "device": link.name if link else "" }
					hub.emit_webhook( webhook_models.EVENT_AUTOMATION_FIRED , data )
				else:
					found = hub.links.get( step[ "device_id" ] )
					if found is None:
						raise DeviceError( "no device to do it on" if not step[ "device_id" ] else "its device is gone" )
					await asyncio.wait_for( _step( hub , found , step ) , _seconds( step ) )
					await asyncio.sleep( GAP_SECONDS )
		finally:
			for lock in locks:
				lock.release()
	except DeviceError as error:
		return f"step {number}: {error}" if number else str( error )
	except TimeoutError:
		return f"step {number}: the device did not answer in time"
	except Exception as error:  # noqa: BLE001 -- reported where the run is shown
		print( f"[devices] {name}: {error!r}" , flush=True )
		return f"step {number}: something went wrong"
	return OK
