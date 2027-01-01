"""Read, and with a number also set, an Apple TV's caption setting.

Companion media commands 12 and 13, with the number in `_mcs`. The name and the
type come from RPMediaControlSession in Apple's Rapport framework. Runs inside the
app's container, with the pairing the app already has, which is never printed:

    docker exec -i apple-tv-controller python - ADDRESS [NUMBER ...] < probes/captions.py
"""
import asyncio
import sys

import pyatv
from pyatv.const import Protocol
from pyatv.protocols.companion.api import MediaControlCommand

from app.core import config , instances
from app.core.db import BUCKET_DEVICES
from app.devices import apple
from app.models import devices , house


def pairing( address: str ) -> dict[ str , str ]:
	manager = instances.Manager.open( config.load() )
	try:
		for row in manager.active():
			with manager.borrow( row.iid ) as store:
				for record in house.listed( store , BUCKET_DEVICES ):
					if record[ "address" ] == address:
						return devices.credentials_of( store , record )
	finally:
		manager.close()
	sys.exit( f"no device at {address}" )


async def main( address: str , wanted: list[ int ] ) -> None:
	key = pairing( address )[ "companion" ]
	found = await apple.find( address )
	if found is None:
		sys.exit( "the TV did not answer" )
	found.set_credentials( Protocol.Companion , key )
	atv = await pyatv.connect( found , asyncio.get_running_loop() , protocol=Protocol.Companion )
	api = atv.apps.main_instance.api

	async def ask( command: MediaControlCommand , fields: dict[ str , int ] | None = None ) -> None:
		try:
			answer = await api.mediacontrol_command( command , fields )
			print( command.name , fields or "" , "->" , answer.get( "_c" ) , flush=True )
		except Exception as error:  # noqa: BLE001 -- a refusal is a finding too
			print( command.name , fields or "" , "-> refused:" , error , flush=True )

	try:
		api.listen_to( "_iMC" , lambda data: print( "event _iMC" , data , flush=True ) )
		await ask( MediaControlCommand.GetCaptionSettings )
		for number in wanted:
			await ask( MediaControlCommand.SetCaptionSettings , { "_mcs": number } )
			await asyncio.sleep( 2 )
			await ask( MediaControlCommand.GetCaptionSettings )
	finally:
		await asyncio.gather( *atv.close() )


asyncio.run( main( sys.argv[ 1 ] , [ int( each ) for each in sys.argv[ 2: ] ] ) )
