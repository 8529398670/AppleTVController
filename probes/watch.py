"""Print AirPods connect/disconnect and volume alerts. Usage: watch.py [SECONDS]"""
import asyncio
import sys

from common import airpods, connect, log
from pyatv.interface import AudioListener


class Listener(AudioListener):
    def volume_update(self, old, new):
        log("volume", old, "->", new)

    def volume_device_update(self, device, old, new):
        log("device volume", device, old, "->", new)

    def outputdevices_update(self, old, new):
        had, has = airpods(old), airpods(new)
        if had and not has:
            log("AirPods DISCONNECTED")
        elif has and not had:
            log("AirPods CONNECTED")


async def main(seconds):
    atv = await connect()
    listener = Listener()  # keep a reference; pyatv only holds a weak one
    atv.audio.listener = listener
    try:
        await asyncio.sleep(1)
        log("outputs:", [d.name for d in atv.audio.output_devices])
        await asyncio.sleep(seconds)
    finally:
        await asyncio.gather(*atv.close())


asyncio.run(main(float(sys.argv[1]) if len(sys.argv) > 1 else 60))
