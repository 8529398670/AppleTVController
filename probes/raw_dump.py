"""Read-only: dump every pushed MRP message as text + hex. Usage: raw_dump.py HOST SECONDS OUTFILE"""
import runpy, sys
from pyatv.protocols.mrp.protocol import MrpProtocol
out = open(sys.argv[3], "w")
orig = MrpProtocol.message_received
def hooked(self, m, d):
    out.write(f"=== {m.type}\n{m}\nHEX {m.SerializeToString().hex()}\n"); out.flush()
    return orig(self, m, d)
MrpProtocol.message_received = hooked
sys.argv = ["route_probe.py", sys.argv[1], sys.argv[2]]
runpy.run_path(__file__.replace("raw_dump", "route_probe"), run_name="__main__")
