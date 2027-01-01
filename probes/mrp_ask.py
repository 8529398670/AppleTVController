"""Read-only: ask an Apple TV for its volume, what volume control it has, and whether it is muted.

pyatv never sends these three, and has no name for the last one. Every message is also
printed as HEX, which mediaremote/decode.m turns into Apple's own names:

    python probes/mrp_ask.py > out.txt
"""
import asyncio, uuid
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

found = []
orig = MrpProtocol.message_received
def hooked(self, m, d):
    print("RECV", m.type, flush=True); print("HEX", m.SerializeToString().hex(), flush=True)
    if not found: found.append(self)
    return orig(self, m, d)
MrpProtocol.message_received = hooked

async def main():
    loop = asyncio.get_running_loop()
    st = await open_storage(loop)
    atv = await pyatv.connect(await find(loop, HOST, st), loop, storage=st)
    try:
        await asyncio.sleep(2)
        p = found[0]
        uid = pb.extract_inner(p.device_info).deviceUID
        print("TV uid", uid, "playing", (await atv.metadata.playing()).device_state, "outputs", [str(d) for d in atv.audio.output_devices])
        ids = {"none": None, "tv": uid}
        for d in atv.audio.output_devices: ids[d.name] = d.identifier
        for label, kind, field in (("GetVolume", 49, 53), ("GetCaps", 62, 66), ("GetMuted", 126, 98)):
            for who, i in ids.items():
                print(f"ASK {label} {who}", flush=True)
                try: await p.send_and_receive(msg(kind, field, text(1, i) if i else b""), timeout=3)
                except Exception as ex: print("  no answer:", type(ex).__name__, flush=True)
    finally:
        await asyncio.gather(*atv.close())
asyncio.run(asyncio.wait_for(main(), 50))
