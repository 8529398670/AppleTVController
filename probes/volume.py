"""Set volume, only if the AirPods are connected. Usage: volume.py 0-100"""
import asyncio
import sys

from common import airpods, connect, log


async def main(level):
    atv = await connect()
    try:
        await asyncio.sleep(1)
        if airpods(atv.audio.output_devices) is None:
            log("AirPods not connected; volume left alone")
            return
        await atv.audio.set_volume(level)
        log("volume is now", atv.audio.volume)
    finally:
        await asyncio.gather(*atv.close())


if len(sys.argv) != 2:
    sys.exit(__doc__)
asyncio.run(main(float(sys.argv[1])))
