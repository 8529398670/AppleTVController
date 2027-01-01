"""Reading a streaming service's public web page, for what a link does not say."""
from __future__ import annotations

import urllib.request

SECONDS = 8
MAX_BYTES = 3_000_000
AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"


def read( url: str ) -> str:
	"""url is always one this app put together itself, never one handed to it:
	an id somebody pasted goes into a fixed https address. Blocking."""
	request = urllib.request.Request( url , headers={ "User-Agent": AGENT , "Accept-Language": "en-US,en" } )
	with urllib.request.urlopen( request , timeout=SECONDS ) as answer:  # noqa: S310 -- see above
		return str( answer.read( MAX_BYTES ).decode( "utf-8" , "replace" ) )
