"""Opening a Prime Video link in its Apple TV app.

That app refuses the web address people copy from a browser and takes only
https://app.primevideo.com/detail?gti=..., which its phone app shares (January
2027, tvOS 27.3). The gti is the title's long id, and the title's own web page
says it."""
from __future__ import annotations

import re
from urllib.parse import parse_qs , urlsplit

from app.devices import page
from app.devices.driver import DeviceError

APP_LINK = "https://app.primevideo.com/detail?gti="
GTI_HOSTS = frozenset( { "app.primevideo.com" , "watch.amazon.com" } )
HOSTS = frozenset( { "primevideo.com" , "amazon.com" } )
# It knows amazon.com's ids too, whose own pages do not say the gti as plainly.
PAGE = "https://www.primevideo.com/detail/"
_GTI = re.compile( r"amzn1\.dv\.gti\.[0-9a-f-]{36}" )
_PAGE_GTI = re.compile( rf'"pageTitleId"\s*:\s*"({_GTI.pattern})"' )
_DETAIL = re.compile( r"/detail/(?:[^/]+/)?([A-Z0-9]{10,30})(?:/|$)" )


def _page_of( link: str ) -> str:
	"""The web page of the title a link names, or ""."""
	parts = urlsplit( link )
	host = ( parts.hostname or "" ).lower().removeprefix( "www." )
	found = _DETAIL.search( parts.path ) if host in HOSTS and parts.scheme in ( "http" , "https" ) else None
	if not found or ( host == "amazon.com" and "/video/" not in parts.path ):
		return ""
	return PAGE + found[ 1 ]


def app_link( link: str ) -> str:
	"""The link as the app takes it. Anything that is not Prime Video's comes
	back as it is. Blocking: it may read the title's page."""
	try:
		parts = urlsplit( link )
		where = _page_of( link )
	except ValueError:
		return link
	if ( parts.hostname or "" ).lower() in GTI_HOSTS:
		gti = parse_qs( parts.query ).get( "gti" , [ "" ] )[ 0 ]
		return APP_LINK + gti if _GTI.fullmatch( gti ) else link
	if not where:
		return link
	try:
		found = _PAGE_GTI.search( page.read( where ) )
	except OSError:
		found = None
	if not found:
		raise DeviceError( "Prime Video did not say what that link is. A link shared from its phone app should work" )
	return APP_LINK + found[ 1 ]
