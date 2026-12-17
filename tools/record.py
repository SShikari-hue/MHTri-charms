"""Record frame counter -> channel 1 (value seen at the end of each cycle) to a json file."""
import os, sys, time, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))
import dolphin_mem, charms_core as C
out, secs = sys.argv[1], float(sys.argv[2])
m = None
while not m:
    m = dolphin_mem.attach(); time.sleep(0.2)
ring, fr = C.RING[m.region] + 2, C.FRAME[m.region]
rec = {}
t0 = time.time(); last = None
while time.time() - t0 < secs:
    f = m.u32(fr); c = m.u16(ring)
    if m.u32(fr) == f:
        rec[f] = c
    time.sleep(0.001)
json.dump(rec, open(out, 'w'))
print(len(rec), min(rec), max(rec))
