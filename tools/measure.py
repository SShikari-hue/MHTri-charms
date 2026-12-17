"""Log channel 1 steps per game-loop cycle from a running Dolphin (read-only)."""
import os, sys, time, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))
import dolphin_mem, charms_core as C
secs = float(sys.argv[1]) if len(sys.argv) > 1 else 15
m = dolphin_mem.attach(); assert m, 'no dolphin'
ring, fr = C.RING[m.region] + 2, C.FRAME[m.region]
pos = {}
v = 16
for i in range(C.LOOP): pos[v] = i; v = C.lcg(v)
last = (m.u32(fr), m.u16(ring)); hist = collections.Counter(); odd = []
t0 = time.time()
while time.time() - t0 < secs:
    f, c = m.u32(fr), m.u16(ring)
    if f != last[0]:
        df = (f - last[0]) & 0xFFFFFFFF
        steps = (pos.get(c, 0) - pos.get(last[1], 0)) % C.LOOP
        hist[(df, steps)] += 1
        if steps != df: odd.append((round(time.time() - t0, 2), df, steps))
        last = (f, c)
    time.sleep(0.002)
print(m.game, 'frames->steps', sorted(hist.items()))
print('odd', len(odd), odd[:30])
