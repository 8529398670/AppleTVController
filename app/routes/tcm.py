"""The films Watch TCM has now, over HTTP and MCP: app/devices/tcm.py."""
from __future__ import annotations

from typing import Annotated , Literal

from msgspec import Meta
from starlette.requests import Request

from app.apidocs import QUERY , Reply , route
from app.apidocs import Request as RequestType
from app.devices import tcm
from app.devices.driver import DeviceError
from app.routes.devices import refusal
from app.routes.helpers import DateTime
from app.routes.mcp_tools import devices_on

Sort = Literal[ "recently_added" , "expiring_soon" , "new_to_old" , "old_to_new" , "a_to_z" , "z_to_a" ]
# The field each goes by, and whether the largest comes first.
SORTS = {
	"recently_added": ( "added_at" , True ) , "expiring_soon": ( "expires_at" , False ) , "new_to_old": ( "released" , True ) ,
	"old_to_new": ( "released" , False ) , "a_to_z": ( "title" , False ) , "z_to_a": ( "title" , True ) ,
}


class ListFilms( RequestType ):
	q: Annotated[ str , QUERY , Meta( description="Keep films whose title contains this, in any case." ) ] = ""
	genre: Annotated[ str , QUERY , Meta( description="Keep films of this genre, in any case: Comedy, Noir, Western." ) ] = ""
	sort: Annotated[ Sort , QUERY , Meta( description="The same orders as the TCM app's menu, which opens with recently_added." ) ] = "recently_added"


class Film( Reply ):
	"""A film in Watch TCM."""

	id: Annotated[ str , Meta( description="TCM's id for it." ) ]
	title: str
	year: int | None
	genres: list[ str ]
	added_at: DateTime
	expires_at: Annotated[ DateTime , Meta( description="When TCM takes it down." ) ]
	url: Annotated[ str , Meta( description="Its page on tcm.com." ) ]


class FilmList( Reply ):
	films: list[ Film ]
	total: int
	updated_at: Annotated[ DateTime , Meta( description="When TCM was last asked. Older than an hour when it is not answering." ) ]


@route(
	"GET /api/tcm/films" , summary="The films on Watch TCM now" ,
	tag="TCM" , feature="devices" , errors=( 409 , ) ,
	description="The list changes all the time. It is kept for an hour, and the last one is given while TCM does not answer. Answers 409 when there is none yet." ,
	mcp="tcm_films" , read_only=True , enabled=devices_on ,
)
def list_films( request: Request , body: ListFilms ) -> FilmList:
	try:
		rows , updated_at = tcm.FILMS.current()
	except DeviceError as error:
		raise refusal( error ) from None
	title , genre = body.q.strip().casefold() , body.genre.strip().casefold()
	rows = [ row for row in rows if title in row[ "title" ].casefold() and ( not genre or genre in ( each.casefold() for each in row[ "genres" ] ) ) ]
	field , largest_first = SORTS[ body.sort ]
	rows.sort( key=lambda row: row[ field ].casefold() , reverse=largest_first )
	films = [ Film( **{ name: row[ name ] for name in Film.__struct_fields__ } ) for row in rows ]
	return FilmList( films=films , total=len( films ) , updated_at=updated_at )
