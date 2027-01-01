"""Shared connection settings for the probes."""
import asyncio
import sys
import time
from pathlib import Path

import pyatv
from pyatv.storage.file_storage import FileStorage

HOST = "192.168.5.18"  # Family Room (2)
AIRPODS_ID = "34:0E:22:C0:71:6F"  # 636's AirPods Pro 3
CONF = Path(__file__).resolve().parent.parent / "pyatv.conf"


def log(*args):
    print(time.strftime("%H:%M:%S"), *args, flush=True)


async def open_storage(loop):
    storage = FileStorage(str(CONF), loop)
    await storage.load()
    return storage


async def find(loop, host, storage, attempts=4):
    """Scan for host, retrying because a single scan sometimes gets no answer."""
    for _ in range(attempts):
        confs = await pyatv.scan(loop, hosts=[host], storage=storage)
        if confs:
            return confs[0]
    sys.exit(f"No Apple TV answered at {host}")


async def connect(host=HOST):
    loop = asyncio.get_running_loop()
    storage = await open_storage(loop)
    conf = await find(loop, host, storage)
    return await pyatv.connect(conf, loop, storage=storage)


def airpods(devices):
    return next((d for d in devices if d.identifier == AIRPODS_ID), None)
