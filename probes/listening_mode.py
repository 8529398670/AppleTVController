"""Set the noise control mode of the AirPods connected to an Apple TV (MRP SetListeningMode, 110).

Changes the AirPods' mode and does not put it back, so note the mode first. Modes are sent in
the order given, 8 seconds apart. Without AirPods on the TV, nothing is sent.

    python probes/listening_mode.py AudioTransparency ActiveNoiseCancellation > out.txt

Modes: Normal, ActiveNoiseCancellation, AudioTransparency, Automatic.
Every message received is also printed as HEX, for mediaremote/decode.m.
"""
import asyncio, re, sys, uuid
import pyatv
from pyatv.protocols.mrp import protobuf as pb
from pyatv.protocols.mrp.protocol import MrpProtocol
from common import HOST, find, open_storage

def varint(n):
    out = b""
    while True:
        b, n = n & 127, n >> 7
        out += bytes([b | (128 if n else 0)])
        if not n: return out

def msg(kind, field=None, inner=b""):
    raw = varint(8) + varint(kind)
    if field: raw += varint(field << 3 | 2) + varint(len(inner)) + inner
    m = pb.ProtocolMessage.FromString(raw)
    m.uniqueIdentifier = str(uuid.uuid4()).upper()
    return m

def text(n, s): return varint(n << 3 | 2) + varint(len(s)) + s.encode()

PREFIX = "AVOutputDeviceBluetoothListeningMode"
MODES = {"Normal", "ActiveNoiseCancellation", "AudioTransparency", "Automatic"}
found = []
orig = MrpProtocol.message_received
def hooked(self, m, d):
    print("RECV", m.type, flush=True); print("HEX", m.SerializeToString().hex(), flush=True)
    if not found: found.append(self)
    return orig(self, m, d)
MrpProtocol.message_received = hooked

async def main():
    modes = sys.argv[1:]
    if not modes or set(modes) - MODES: sys.exit("modes: " + " ".join(sorted(MODES)))
    loop = asyncio.get_running_loop()
    st = await open_storage(loop)
    atv = await pyatv.connect(await find(loop, HOST, st), loop, storage=st)
    try:
        await asyncio.sleep(2)
        p = found[0]
        tv = pb.extract_inner(p.device_info).deviceUID
        others = [d for d in atv.audio.output_devices if d.identifier != tv]
        print("outputs", [str(d) for d in atv.audio.output_devices], flush=True)
        # AirPods are listed by Bluetooth address, HomePods by UUID.
        pods = [d for d in others if re.fullmatch(r"([0-9A-F]{2}:){5}[0-9A-F]{2}", d.identifier or "", re.I)]
        if len(pods) != 1:
            print("NOTHING SENT: expected one pair of AirPods, found", len(pods), flush=True)
            return
        for mode in modes:
            print("SET", mode, flush=True)
            inner = text(1, PREFIX + mode) + text(2, pods[0].identifier)
            try: await p.send_and_receive(msg(110, 92, inner), timeout=3)
            except Exception as ex: print("  no answer:", type(ex).__name__, ex, flush=True)
            await asyncio.sleep(8)
    finally:
        await asyncio.gather(*atv.close())
asyncio.run(asyncio.wait_for(main(), 90))
