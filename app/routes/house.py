"""Scenes, schedules, automations and the history: what the house does with its
devices by itself, and what it remembers.

Anyone signed in may make, change and run all of them. A viewer only reads."""
from __future__ import annotations

import asyncio
from typing import Annotated , Any , ClassVar , Literal

from msgspec import UNSET , Meta , UnsetType , structs
from starlette.requests import Request

from app.apidocs import PATH , QUERY , Reply , route
from app.apidocs import Request as RequestType
from app.core.db import BUCKET_AUTOMATIONS , BUCKET_DEVICES , BUCKET_HISTORY , BUCKET_SCENES , BUCKET_SCHEDULES , Record , Store
from app.core.logs import KIND_ADMIN
from app.core.security import actor_from
from app.devices import runner
from app.devices.driver import DeviceError
from app.models import RestoreError , automations , house , schedules , steps , to_iso , utc_now
from app.models.house import HouseError , StaleRecordError
from app.routes.admin import OkReply
from app.routes.devices import Action , Button , house_store , hub_of , refusal
from app.routes.helpers import DateTime , Dir , Page , Paged , Refused , match_rows , restore_refusal , sorted_page
from app.routes.logs import audit
from app.routes.mcp_tools import devices_on

MAX_SCENES = 100
# A scene that is over by then answers how it went; a longer one that it runs.
WATCH_SECONDS = 6
ICONS = ( "film" , "tv" , "moon-stars" , "sun" , "music-note-beamed" , "controller" , "cup-hot" , "headphones" , "volume-mute" , "power" , "house" , "stars" )
Icon = Literal[ "film" , "tv" , "moon-stars" , "sun" , "music-note-beamed" , "controller" , "cup-hot" , "headphones" , "volume-mute" , "power" , "house" , "stars" ]
Trigger = Literal[
	"headphones_connected" , "headphones_disconnected" , "playing_started" , "playing_paused" , "playing_stopped" , "app_opened" , "app_in_front" , "power_on" , "power_off" ,
]

CHANGED = Annotated[ int | None , Meta( description="The version you were looking at: a 409 when somebody changed it since. Left out, the edit goes through." ) ]


class Step( Reply , kw_only=True , forbid_unknown_fields=True ):
	"""One thing to do. Which fields it needs depends on its type."""

	api_name: ClassVar[ str ] = "Step"
	type: Literal[ "press" , "app" , "volume" , "speakers" , "power" , "appearance" , "siri" , "wait" , "scene" , "webhook" ]
	device_id: Annotated[ str , Meta( description="The device to do it on. Left out: the one the scene is run on, or the one that set the automation off." ) ] | UnsetType = UNSET
	button: Annotated[ Button , Meta( description="press: which one." ) ] | UnsetType = UNSET
	action: Annotated[ Action , Meta( description="press: default tap." ) ] | UnsetType = UNSET
	app: Annotated[ str , Meta( description="app: an app's id, or a link one opens." ) ] | UnsetType = UNSET
	level: Annotated[ float , Meta( description="volume: 0 to 100." ) ] | UnsetType = UNSET
	fade: Annotated[ float , Meta( description="volume: seconds to get there, up to 60. Left out: at once." ) ] | UnsetType = UNSET
	speakers: Annotated[ list[ str ] , Meta( description="speakers: what the Apple TV plays through, by the ids from GET /api/devices/{device_id}/speakers." ) ] | UnsetType = UNSET
	on: Annotated[ bool , Meta( description="power: on or off." ) ] | UnsetType = UNSET
	mode: Annotated[ Literal[ "light" , "dark" ] , Meta( description="appearance: how the Apple TV's screens look." ) ] | UnsetType = UNSET
	text: Annotated[ str , Meta( description="siri: what to ask the Apple TV's Siri, such as: Play Yesterday by The Beatles." ) ] | UnsetType = UNSET
	seconds: Annotated[ float , Meta( description="wait: up to 120 in all." ) ] | UnsetType = UNSET
	scene_id: Annotated[ str , Meta( description="scene: whose steps to do. Not inside a scene." ) ] | UnsetType = UNSET
	message: Annotated[ str , Meta( description="webhook: sent with the automation.fired event. Not inside a scene." ) ] | UnsetType = UNSET


STEPS = Annotated[ list[ Step ] , Meta( description="1 to 30, done in order. One that fails ends it." ) ]


def _plain( wanted: list[ Step ] ) -> list[ dict[ str , Any ] ]:
	return [ { key: value for key , value in structs.asdict( step ).items() if value is not UNSET } for step in wanted ]


def _shown( record: Record ) -> list[ Step ]:
	return [ Step( ** step ) for step in record[ "steps" ] ]


def _tell( request: Request , topic: str ) -> None:
	request.app.state.changes.tell_everyone( topic )


def _record_or_404( store: Store , bucket: str , record_id: str ) -> Record:
	record = house.get( store , bucket , record_id )
	if record is None:
		raise Refused( 404 , "no such record" )
	return record


def _saved( record: Record | None ) -> Record:
	if record is None:
		raise Refused( 404 , "no such record" )
	return record


def _delete( request: Request , bucket: str , record_id: str ) -> OkReply:
	_saved( house.delete( house_store( request ) , bucket , record_id , actor_from( request ).user.id ) )
	_tell( request , bucket )
	return OkReply( ok=True )


def _restore( request: Request , bucket: str , record_id: str ) -> Record:
	try:
		record = house.restore( house_store( request ) , bucket , record_id )
	except RestoreError as error:
		raise restore_refusal( error ) from None
	_tell( request , bucket )
	return record


# ---------------------------------------------------------------------------
# scenes
# ---------------------------------------------------------------------------


class Scene( Reply ):
	"""Steps with a name, run with one press."""

	api_name: ClassVar[ str ] = "Scene"
	id: str
	name: str
	icon: Icon
	device_id: Annotated[ str , Meta( description="The device its steps are for when nothing else says. May be empty." ) ]
	steps: list[ Step ]
	version: int
	last_at: DateTime | None
	last_result: Annotated[ str , Meta( description="ok, or what went wrong." ) ]


def _scene( record: Record ) -> Scene:
	return Scene(
		id=record[ "id" ] , name=record[ "name" ] , icon=record[ "icon" ] , device_id=record[ "device_id" ] , steps=_shown( record ) ,
		version=record[ "version" ] , last_at=record[ "last_at" ] , last_result=record[ "last_result" ] ,
	)


class SceneList( Reply ):
	scenes: list[ Scene ]


@route(
	"GET /api/scenes" , summary="The scenes" ,
	tag="Scenes" , feature="devices" , description="Steps with a name, run with one press." ,
	mcp="scenes_list" , read_only=True , enabled=devices_on ,
)
def list_scenes( request: Request ) -> SceneList:
	return SceneList( scenes=[ _scene( each ) for each in house.listed( house_store( request ) , BUCKET_SCENES ) ] )


class CreateScene( RequestType ):
	name: Annotated[ str , Meta( description="1 to 60 characters." ) ]
	steps: STEPS
	icon: Icon = "film"
	device_id: Annotated[ str , Meta( description="The device its steps are for when they name none." ) ] = ""


def _scene_fields( store: Store , name: str , icon: str , device_id: str , wanted: list[ Step ] ) -> Record:
	if device_id and house.get( store , BUCKET_DEVICES , device_id ) is None:
		raise HouseError( "no such device" )
	return { "name": house.clean_name( name ) , "icon": icon , "device_id": device_id , "steps": steps.check( store , _plain( wanted ) , scenes=False ) }


@route(
	"POST /api/scenes" , summary="Make a scene" ,
	tag="Scenes" , feature="devices" , description="A button for several steps: open an app, set the volume, wait, press." ,
	mcp="scene_create" , enabled=devices_on ,
)
def create_scene( request: Request , body: CreateScene ) -> Scene:
	store = house_store( request )
	try:
		fields = _scene_fields( store , body.name , body.icon , body.device_id , body.steps )
		record = house.create( store , BUCKET_SCENES , { ** fields , "last_at": None , "last_result": "" } , actor_from( request ).user.id , MAX_SCENES )
	except HouseError as error:
		raise refusal( error ) from None
	_tell( request , "scenes" )
	return _scene( record )


class ScenePath( RequestType ):
	scene_id: Annotated[ str , PATH , Meta( description="The scene's id, from GET /api/scenes (scenes_list over MCP)." ) ]


class UpdateScene( ScenePath ):
	name: Annotated[ str , Meta( description="1 to 60 characters." ) ]
	steps: STEPS
	icon: Icon = "film"
	device_id: Annotated[ str , Meta( description="The device its steps are for when they name none." ) ] = ""
	version: CHANGED = None


@route(
	"POST /api/scenes/{scene_id}" , summary="Change a scene" ,
	tag="Scenes" , feature="devices" , errors=( 409 , ) , description="Everything about it is replaced by what you send." ,
	mcp="scene_update" , enabled=devices_on ,
)
def update_scene( request: Request , body: UpdateScene ) -> Scene:
	store = house_store( request )
	_record_or_404( store , BUCKET_SCENES , body.scene_id )
	try:
		fields = _scene_fields( store , body.name , body.icon , body.device_id , body.steps )
		record = house.change( store , BUCKET_SCENES , body.scene_id , lambda each: each.update( fields ) , body.version )
	except ( HouseError , StaleRecordError ) as error:
		raise refusal( error ) from None
	_tell( request , "scenes" )
	return _scene( _saved( record ) )


@route(
	"POST /api/scenes/{scene_id}/delete" , summary="Delete a scene" ,
	tag="Scenes" , feature="devices" , description="A schedule or automation that runs it stops working. It can be put back for a few minutes." ,
	mcp="scene_delete" , destructive=True , enabled=devices_on ,
)
def delete_scene( request: Request , body: ScenePath ) -> OkReply:
	return _delete( request , BUCKET_SCENES , body.scene_id )


@route(
	"POST /api/scenes/{scene_id}/restore" , summary="Put back a deleted scene" ,
	tag="Scenes" , feature="devices" , errors=( 409 , ) , description="One deleted in the last few minutes." ,
	mcp="scene_restore" , enabled=devices_on ,
)
def restore_scene( request: Request , body: ScenePath ) -> Scene:
	return _scene( _restore( request , BUCKET_SCENES , body.scene_id ) )


class RunScene( ScenePath ):
	device_id: Annotated[ str , Meta( description="Run it here instead of on the scene's own device. Steps that name a device keep to it." ) ] = ""


class RunReply( Reply ):
	state: Annotated[ Literal[ "done" , "running" , "failed" ] , Meta( description="running: it takes longer than a few seconds and goes on by itself." ) ]
	error: Annotated[ str , Meta( description="What went wrong, when it failed." ) ]


def _watch( request: Request , work: Any ) -> RunReply:
	"""Start a run, and wait a moment to see how it goes."""
	hub = hub_of( request )

	async def begin() -> str:
		task = hub.spawn( work() )
		done , _going = await asyncio.wait( { task } , timeout=WATCH_SECONDS )
		return str( task.result() ) if done else ""

	try:
		result = hub.call( begin )
	except DeviceError as error:
		raise refusal( error ) from None
	if not result:
		return RunReply( state="running" , error="" )
	return RunReply( state="done" , error="" ) if result == runner.OK else RunReply( state="failed" , error=result )


@route(
	"POST /api/scenes/{scene_id}/run" , summary="Run a scene" ,
	tag="Scenes" , feature="devices" , errors=( 409 , ) ,
	description="Answers how it went if it is over within a few seconds, and otherwise that it is running." ,
	mcp="scene_run" , enabled=devices_on ,
)
def run_scene( request: Request , body: RunScene ) -> RunReply:
	record = _record_or_404( house_store( request ) , BUCKET_SCENES , body.scene_id )
	hub = hub_of( request )

	async def work() -> str:
		result = await runner.run( hub , record[ "name" ] , record[ "steps" ] , body.device_id or record[ "device_id" ] )
		hub.later( lambda store: house.note( store , BUCKET_SCENES , record[ "id" ] , { "last_at": to_iso( utc_now() ) , "last_result": result } ) )
		hub.later( lambda _store: hub.tell( "scenes" ) )
		return result

	return _watch( request , work )


# ---------------------------------------------------------------------------
# schedules
# ---------------------------------------------------------------------------


class Schedule( Reply ):
	"""Steps that run at a time, weekly or once."""

	api_name: ClassVar[ str ] = "Schedule"
	id: str
	name: str
	enabled: bool
	days: list[ int ]
	time: str
	at: DateTime | None
	zone: str
	steps: list[ Step ]
	sleep: Annotated[ bool , Meta( description="A device's sleep timer. Set it with POST /api/devices/{device_id}/sleep-timer." ) ]
	version: int
	next_at: Annotated[ DateTime | None , Meta( description="When it runs next. null when it will not." ) ]
	last_at: DateTime | None
	last_result: Annotated[ str , Meta( description="ok, missed (the server was not running), or what went wrong." ) ]


def _schedule( record: Record ) -> Schedule:
	return Schedule(
		id=record[ "id" ] , name=record[ "name" ] , enabled=record[ "enabled" ] , days=record[ "days" ] , time=record[ "time" ] , at=record[ "at" ] ,
		zone=record[ "zone" ] , steps=_shown( record ) , sleep=record[ "sleep" ] , version=record[ "version" ] ,
		next_at=record[ "next_at" ] , last_at=record[ "last_at" ] , last_result=record[ "last_result" ] ,
	)


class ScheduleList( Reply ):
	schedules: list[ Schedule ]


@route(
	"GET /api/schedules" , summary="The schedules" ,
	tag="Schedules" , feature="devices" , description="Sleep timers are among them, with sleep set." ,
	mcp="schedules_list" , read_only=True , enabled=devices_on ,
)
def list_schedules( request: Request ) -> ScheduleList:
	return ScheduleList( schedules=[ _schedule( each ) for each in house.listed( house_store( request ) , BUCKET_SCHEDULES ) ] )


DAYS = Annotated[ list[ int ] , Meta( description="0 is Monday, 6 is Sunday." ) ]
CLOCK = Annotated[ str , Meta( description="Like 21:30, as a clock in zone shows it." ) ]
AT = Annotated[ str , Meta( description="Or the one moment it runs, as an ISO date and time. Without an offset it is in zone." ) ]
ZONE = Annotated[ str , Meta( description="An IANA time zone, like America/New_York." ) ]


class CreateSchedule( RequestType ):
	name: Annotated[ str , Meta( description="1 to 60 characters." ) ]
	zone: ZONE
	steps: STEPS
	days: DAYS = []
	time: CLOCK = ""
	at: AT = ""
	enabled: bool = True


@route(
	"POST /api/schedules" , summary="Make a schedule" ,
	tag="Schedules" , feature="devices" ,
	description="Weekly, with days and time, or once, with at. It starts within half a minute of its time. One that is more than 10 minutes late, because the server was not running, is skipped." ,
	mcp="schedule_create" , enabled=devices_on ,
)
def create_schedule( request: Request , body: CreateSchedule ) -> Schedule:
	try:
		record = schedules.create( house_store( request ) , { ** structs.asdict( body ) , "steps": _plain( body.steps ) } , actor_from( request ).user.id )
	except HouseError as error:
		raise refusal( error ) from None
	audit( request , KIND_ADMIN , "schedule created" , { "schedule_id": record[ "id" ] , "name": record[ "name" ] } )
	_tell( request , "schedules" )
	return _schedule( record )


class SchedulePath( RequestType ):
	schedule_id: Annotated[ str , PATH , Meta( description="The schedule's id, from GET /api/schedules (schedules_list over MCP)." ) ]


class UpdateSchedule( SchedulePath ):
	name: Annotated[ str , Meta( description="1 to 60 characters." ) ]
	zone: ZONE
	steps: STEPS
	days: DAYS = []
	time: CLOCK = ""
	at: AT = ""
	enabled: bool = True
	version: CHANGED = None


@route(
	"POST /api/schedules/{schedule_id}" , summary="Change a schedule" ,
	tag="Schedules" , feature="devices" , errors=( 409 , ) , description="Everything about it is replaced by what you send." ,
	mcp="schedule_update" , enabled=devices_on ,
)
def update_schedule( request: Request , body: UpdateSchedule ) -> Schedule:
	store = house_store( request )
	if _record_or_404( store , BUCKET_SCHEDULES , body.schedule_id )[ "sleep" ]:
		raise Refused( 409 , "a sleep timer is set on the remote" )
	try:
		record = schedules.update( store , body.schedule_id , { ** structs.asdict( body ) , "steps": _plain( body.steps ) } , body.version )
	except ( HouseError , StaleRecordError ) as error:
		raise refusal( error ) from None
	audit( request , KIND_ADMIN , "schedule changed" , { "schedule_id": body.schedule_id } )
	_tell( request , "schedules" )
	return _schedule( _saved( record ) )


@route(
	"POST /api/schedules/{schedule_id}/delete" , summary="Delete a schedule" ,
	tag="Schedules" , feature="devices" , description="It can be put back for a few minutes." ,
	mcp="schedule_delete" , destructive=True , enabled=devices_on ,
)
def delete_schedule( request: Request , body: SchedulePath ) -> OkReply:
	audit( request , KIND_ADMIN , "schedule deleted" , { "schedule_id": body.schedule_id } )
	return _delete( request , BUCKET_SCHEDULES , body.schedule_id )


@route(
	"POST /api/schedules/{schedule_id}/restore" , summary="Put back a deleted schedule" ,
	tag="Schedules" , feature="devices" , errors=( 409 , ) , description="One deleted in the last few minutes. What it missed meanwhile stays missed." ,
	mcp="schedule_restore" , enabled=devices_on ,
)
def restore_schedule( request: Request , body: SchedulePath ) -> Schedule:
	_restore( request , BUCKET_SCHEDULES , body.schedule_id )
	store = house_store( request )
	schedules.refresh( store , body.schedule_id )
	return _schedule( _record_or_404( store , BUCKET_SCHEDULES , body.schedule_id ) )


# ---------------------------------------------------------------------------
# automations
# ---------------------------------------------------------------------------


class Automation( Reply ):
	"""When something happens, and it is the right moment, do these steps."""

	api_name: ClassVar[ str ] = "Automation"
	id: str
	name: str
	enabled: bool
	trigger: Trigger
	device_id: str
	app: str
	after: str
	before: str
	days: list[ int ]
	zone: str
	cooldown_seconds: int
	steps: list[ Step ]
	version: int
	runs: Annotated[ int , Meta( description="How often it has run." ) ]
	last_at: DateTime | None
	last_result: Annotated[ str , Meta( description="ok, or what went wrong." ) ]


def _automation( record: Record ) -> Automation:
	kept = { name: record[ name ] for name in Automation.__struct_fields__ if name != "steps" }
	return Automation( ** kept , steps=_shown( record ) )


class AutomationList( Reply ):
	automations: list[ Automation ]


@route(
	"GET /api/automations" , summary="The automations" ,
	tag="Automations" , feature="devices" , description="With when each last ran and how it went." ,
	mcp="automations_list" , read_only=True , enabled=devices_on ,
)
def list_automations( request: Request ) -> AutomationList:
	return AutomationList( automations=[ _automation( each ) for each in house.listed( house_store( request ) , BUCKET_AUTOMATIONS ) ] )


TRIGGER_DEVICE = Annotated[ str , Meta( description="Only on this device. Empty: on any." ) ]
ONLY_APP = Annotated[ str , Meta( description="Only while this app is the one playing. Empty: any." ) ]
AFTER = Annotated[ str , Meta( description="Only from this time of day, like 22:00. Give before as well; it may be earlier, for over midnight." ) ]
BEFORE = Annotated[ str , Meta( description="Only until this time of day." ) ]
ONLY_DAYS = Annotated[ list[ int ] , Meta( description="Only on these days: 0 is Monday, 6 is Sunday. Empty: any." ) ]
COOLDOWN = Annotated[ int , Meta( description="Not again within this many seconds. Default 10." ) ]


class CreateAutomation( RequestType ):
	name: Annotated[ str , Meta( description="1 to 60 characters." ) ]
	trigger: Trigger
	steps: STEPS
	zone: ZONE
	device_id: TRIGGER_DEVICE = ""
	app: ONLY_APP = ""
	after: AFTER = ""
	before: BEFORE = ""
	days: ONLY_DAYS = []
	cooldown_seconds: COOLDOWN = 10
	enabled: bool = True


@route(
	"POST /api/automations" , summary="Make an automation" ,
	tag="Automations" , feature="devices" ,
	description="Steps that name no device are done on the one that set it off. What an automation does never sets off another." ,
	mcp="automation_create" , enabled=devices_on ,
)
def create_automation( request: Request , body: CreateAutomation ) -> Automation:
	try:
		record = automations.create( house_store( request ) , { ** structs.asdict( body ) , "steps": _plain( body.steps ) } , actor_from( request ).user.id )
	except HouseError as error:
		raise refusal( error ) from None
	audit( request , KIND_ADMIN , "automation created" , { "automation_id": record[ "id" ] , "name": record[ "name" ] } )
	_tell( request , "automations" )
	return _automation( record )


class AutomationPath( RequestType ):
	automation_id: Annotated[ str , PATH , Meta( description="The automation's id, from GET /api/automations (automations_list over MCP)." ) ]


class UpdateAutomation( AutomationPath ):
	name: Annotated[ str , Meta( description="1 to 60 characters." ) ]
	trigger: Trigger
	steps: STEPS
	zone: ZONE
	device_id: TRIGGER_DEVICE = ""
	app: ONLY_APP = ""
	after: AFTER = ""
	before: BEFORE = ""
	days: ONLY_DAYS = []
	cooldown_seconds: COOLDOWN = 10
	enabled: bool = True
	version: CHANGED = None


@route(
	"POST /api/automations/{automation_id}" , summary="Change an automation" ,
	tag="Automations" , feature="devices" , errors=( 409 , ) , description="Everything about it is replaced by what you send." ,
	mcp="automation_update" , enabled=devices_on ,
)
def update_automation( request: Request , body: UpdateAutomation ) -> Automation:
	store = house_store( request )
	_record_or_404( store , BUCKET_AUTOMATIONS , body.automation_id )
	try:
		record = automations.update( store , body.automation_id , { ** structs.asdict( body ) , "steps": _plain( body.steps ) } , body.version )
	except ( HouseError , StaleRecordError ) as error:
		raise refusal( error ) from None
	audit( request , KIND_ADMIN , "automation changed" , { "automation_id": body.automation_id } )
	_tell( request , "automations" )
	return _automation( _saved( record ) )


@route(
	"POST /api/automations/{automation_id}/delete" , summary="Delete an automation" ,
	tag="Automations" , feature="devices" , description="It can be put back for a few minutes." ,
	mcp="automation_delete" , destructive=True , enabled=devices_on ,
)
def delete_automation( request: Request , body: AutomationPath ) -> OkReply:
	audit( request , KIND_ADMIN , "automation deleted" , { "automation_id": body.automation_id } )
	return _delete( request , BUCKET_AUTOMATIONS , body.automation_id )


@route(
	"POST /api/automations/{automation_id}/restore" , summary="Put back a deleted automation" ,
	tag="Automations" , feature="devices" , errors=( 409 , ) , description="One deleted in the last few minutes, with its steps and conditions." ,
	mcp="automation_restore" , enabled=devices_on ,
)
def restore_automation( request: Request , body: AutomationPath ) -> Automation:
	return _automation( _restore( request , BUCKET_AUTOMATIONS , body.automation_id ) )


class RunAutomation( AutomationPath ):
	device_id: Annotated[ str , Meta( description="The device to act as if it had set it off. Needed when the automation is for any device." ) ] = ""


@route(
	"POST /api/automations/{automation_id}/run" , summary="Try an automation now" ,
	tag="Automations" , feature="devices" , errors=( 409 , ) ,
	description="Does its steps whether or not it is switched on, and whatever its conditions say." ,
	mcp="automation_run" , enabled=devices_on ,
)
def run_automation( request: Request , body: RunAutomation ) -> RunReply:
	record = _record_or_404( house_store( request ) , BUCKET_AUTOMATIONS , body.automation_id )
	hub = hub_of( request )
	return _watch( request , lambda: hub.rules.fire( record , body.device_id ) )


# ---------------------------------------------------------------------------
# history
# ---------------------------------------------------------------------------


class Entry( Reply ):
	"""One title, one sitting."""

	api_name: ClassVar[ str ] = "HistoryEntry"
	id: str
	device_id: str
	device_name: str
	app_id: str
	app_name: str
	title: str
	artist: str
	album: str
	series: str
	season: int | None
	episode: int | None
	media: str
	total: Annotated[ float | None , Meta( description="How long the title is, in seconds." ) ]
	seconds: Annotated[ int , Meta( description="How long it played. Pauses do not count." ) ]
	started_at: DateTime
	ended_at: DateTime


class ListHistory( Page ):
	q: Annotated[ str , QUERY , Meta( description="Only entries with this in the title, artist, series or app." ) ] = ""
	device_id: Annotated[ str , QUERY , Meta( description="Only this device's." ) ] = ""
	sort: Annotated[ Literal[ "title" , "app_name" , "device_name" , "seconds" , "started_at" ] , QUERY , Meta( description="Default: the latest first." ) ] = ""  # type: ignore[assignment]
	dir: Dir = ""  # type: ignore[assignment]


class HistoryPage( Paged ):
	history: list[ Entry ]
	seconds: Annotated[ int , Meta( description="How long all the matching entries played, not only this page's." ) ]


@route(
	"GET /api/history" , summary="What was watched and listened to" ,
	tag="History" , feature="devices" , description="One entry per title per sitting. Kept for history.retention_days." ,
	mcp="history_list" , read_only=True , enabled=devices_on ,
)
def list_history( request: Request , body: ListHistory ) -> HistoryPage:
	records = [ each for each in house.listed( house_store( request ) , BUCKET_HISTORY ) if body.device_id in ( "" , each[ "device_id" ] ) ]
	records = match_rows( records , body.q , "title" , "artist" , "series" , "app_name" )
	records.sort( key=lambda each: each[ "started_at" ] , reverse=True )
	cut = sorted_page( records , body.sort , body.dir , body )
	rows = [ Entry( ** { name: each[ name ] for name in Entry.__struct_fields__ } ) for each in cut[ "rows" ] ]
	return HistoryPage( history=rows , seconds=sum( each[ "seconds" ] for each in records ) , next=cut[ "next" ] , total=cut[ "total" ] )


class EntryPath( RequestType ):
	entry_id: Annotated[ str , PATH , Meta( description="The entry's id, from GET /api/history (history_list over MCP)." ) ]


@route(
	"POST /api/history/{entry_id}/delete" , summary="Delete a history entry" ,
	bulk=True ,
	tag="History" , feature="devices" , description="It can be put back for a few minutes." ,
	mcp="history_delete" , destructive=True , enabled=devices_on ,
)
def delete_entry( request: Request , body: EntryPath ) -> OkReply:
	return _delete( request , BUCKET_HISTORY , body.entry_id )


@route(
	"POST /api/history/{entry_id}/restore" , summary="Put back a deleted history entry" ,
	bulk=True ,
	tag="History" , feature="devices" , errors=( 409 , ) , description="One deleted in the last few minutes." ,
	mcp="history_restore" , enabled=devices_on ,
)
def restore_entry( request: Request , body: EntryPath ) -> OkReply:
	_restore( request , BUCKET_HISTORY , body.entry_id )
	return OkReply( ok=True )
