"""Read-only: print audio route info an Apple TV pushes. Usage: route_probe.py HOST [SECONDS] | --selftest"""
import asyncio, sys, time
import pyatv
from pyatv.const import Protocol
from pyatv.protocols.mrp import protobuf as pb
from pyatv.protocols.mrp.protocol import MrpProtocol
from common import find, open_storage

T0 = time.time()
FIELDS = ("name", "uniqueIdentifier", "modelID", "deviceType", "deviceSubType", "transportType",
          "batteryLevel", "bluetoothID", "isAppleAccessory", "currentBluetoothListeningMode",
          "isLocalDevice", "volume")

def walk(msg, out):
    """Collect every audioRoute at any depth."""
    for fd, val in msg.ListFields():
        if fd.name == "audioRoute":
            # 'type' is mis-declared in the .proto, so show raw bytes too
            out.append((val.name, val.SerializeToString().hex()))
        elif fd.type == fd.TYPE_MESSAGE:
            for item in ([val] if hasattr(val, "ListFields") else val):
                if hasattr(item, "ListFields"):
                    walk(item, out)

def show(message):
    name = pb.ProtocolMessage.Type.Name(message.type)
    print(f"[{time.time()-T0:5.1f}s] {name}", flush=True)
    if message.type == pb.UPDATE_OUTPUT_DEVICE_MESSAGE:
        inner = pb.extract_inner(message)
        for kind in ("outputDevices", "clusterAwareOutputDevices"):
            for dev in getattr(inner, kind):
                vals = {}
                for f in FIELDS:
                    if dev.HasField(f):
                        enum = dev.DESCRIPTOR.fields_by_name[f].enum_type
                        v = getattr(dev, f)
                        vals[f] = enum.values_by_number[v].name if enum else v
                print("   ", kind, vals, flush=True)
    elif message.type in (pb.DEVICE_INFO_MESSAGE, pb.DEVICE_INFO_UPDATE_MESSAGE):
        inner = pb.extract_inner(message)
        print("    grouped:", [(d.name, d.modelID) for d in inner.groupedDevices], flush=True)
    elif "VOLUME" in name:
        print("   ", str(message).replace("\n", " "), flush=True)
    routes = []
    walk(message, routes)
    for r in routes:
        print("    audioRoute", r, flush=True)

orig = MrpProtocol.message_received
def hooked(self, message, data):
    try:
        show(message)
    except Exception as ex:
        print("    probe error:", repr(ex), flush=True)
    return orig(self, message, data)
MrpProtocol.message_received = hooked

async def main(host, seconds):
    loop = asyncio.get_running_loop()
    storage = await open_storage(loop)
    atv = await pyatv.connect(await find(loop, host, storage), loop, storage=storage)
    try:
        await asyncio.sleep(seconds)
        print("pyatv output_devices:", [str(d) for d in atv.audio.output_devices])
    finally:
        await asyncio.gather(*atv.close())

if sys.argv[1] == "--selftest":
    from pyatv.protocols.mrp import messages
    m = messages.create(pb.UPDATE_OUTPUT_DEVICE_MESSAGE)
    d = pb.extract_inner(m).outputDevices.add()
    d.name, d.deviceType, d.deviceSubType, d.batteryLevel = "Fake AirPods", 2, 2, 0.5
    show(m)
    m = messages.create(pb.SET_STATE_MESSAGE)
    c = pb.extract_inner(m).playbackQueue.contentItems.add()
    c.metadata.audioRoute.name = "Fake AirPods"
    show(m)
else:
    asyncio.run(main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 20))
