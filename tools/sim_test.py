"""End-to-end check of the recording approach on a simulated game (no Dolphin needed).

The fake game runs at 30 cycles/s: at the start of each cycle it increments the counter, draws channel 1 once,
reads the pad; villagers draw channel 1 at pseudo-random (but deterministic, state-dependent) cycles; on the
result screen, A seen on cycle P makes the charms appraised on cycle P + 4. 'Save states' snapshot all of it.
"""
import os, sys, struct, threading, time, json, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))
import charms_core as C

D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'charms.json')))
ITEMS = [442, 440, 442]


class Game:
    def __init__(self):
        self.frame, self.ch1, self.npc_timer, self.npc_seed = 268600, 12345, 7, 99
        self.wait, self.hold, self.prev_hold, self.got = None, 0, 0, None
        self.input = 0
        self.lock = threading.Lock()

    def state(self):
        return (self.frame, self.ch1, self.npc_timer, self.npc_seed, self.wait, self.got)

    def load(self, st):
        with self.lock:
            self.frame, self.ch1, self.npc_timer, self.npc_seed, self.wait, self.got = st
            self.prev_hold = 0

    def cycle(self):
        with self.lock:
            self.frame += 1
            self.ch1 = C.lcg(self.ch1)
            self.hold = self.input
            pressed = self.hold & ~self.prev_hold
            self.prev_hold = self.hold
            # villagers before the result task (deterministic from the state)
            self.npc_timer -= 1
            if self.npc_timer <= 0:
                self.ch1 = C.lcg(self.ch1)
                self.npc_seed = (self.npc_seed * 1103515245 + 12345) & 0x7FFFFFFF
                self.npc_timer = 3 + self.npc_seed % 90
            # result screen
            if self.wait is None and self.got is None and pressed & 0x10:
                self.wait = 0
            elif self.wait is not None:
                self.wait += 1
                if self.wait > 3:
                    self.got = (self.frame, C.appraise(D, self.ch1, ITEMS))
                    v = self.ch1
                    self.ch1 = self._after(v)
                    self.wait = None

    def _after(self, v):
        """channel 1 after the appraisal's own draws"""
        r = C.Ring(v)
        for it in C.game_order(ITEMS):
            C.shard_roll(D, r, it - 110) if it in C.SHARDS else C.talisman_roll(D, r, it - 440)
        return r.v


class FakeMem:
    region, game = 'eu', b'RMHP08'

    def __init__(self, g):
        self.g = g

    def u16(self, a):
        g = self.g
        if a == C.RING['eu'] + 2:
            return g.ch1
        if a == C.PAD['eu']:
            return g.hold
        raise ValueError(hex(a))

    def u32(self, a):
        return self.g.frame

    def read(self, a, n):
        if a == C.QRESULT['eu'] + 0x304:
            b = b''.join(struct.pack('>Hh', it, ITEMS.count(it)) for it in dict.fromkeys(ITEMS))
            return b + b'\0' * (n - len(b))
        raise ValueError


def run(g, stop):
    t = time.perf_counter()
    while not stop.is_set():
        g.cycle()
        t += 1 / 30
        time.sleep(max(0, t - time.perf_counter()))


g = Game()
stop = threading.Event()
threading.Thread(target=run, args=(g, stop), daemon=True).start()
trk = C.Tracker(lambda: FakeMem(g))
time.sleep(0.5)
st = g.state()                                 # save state
time.sleep(8)                                  # record 8 s without pressing
target = {'slots': 2, 'skills': []}
ok = 0
for trial in range(4):
    g.load(st)                                 # load state
    time.sleep(0.4)
    f, ch1, line = trk.snapshot()
    assert line, 'not replaying'
    p = C.timeline_plan(D, line, f, ITEMS, target, limit=1000)
    k, want = next((k, r) for k, r in p['hits'] if k >= 30 + trial * 7)
    T = f + k                                  # press during cycle T
    if trial == 0:
        # timer path
        tm = C.PressTimer(trk, T, want)
        while tm.state in ('sync', 'count') and (tm.remaining() is None or tm.remaining() > 0):
            time.sleep(0.0005)
        g.input = 0x10; time.sleep(0.15); g.input = 0
        while tm.state in ('count', 'check'):
            time.sleep(0.01)
        print('timer state', tm.state, 'error cycles', tm.error_cycles)
    else:
        while g.frame < T:
            time.sleep(0.0005)
        time.sleep(0.012)                      # mid-cycle
        g.input = 0x10; time.sleep(0.15); g.input = 0
    time.sleep(0.4)
    got = g.got
    same = got and C.key(got[1]) == C.key(want)
    ld = trk.last_draw()
    print('trial', trial, 'pressed in', T, 'draw on', got and got[0], 'match', same, 'last_draw', ld,
          'app says', ld and ld[1] is not None and C.key(C.appraise(D, ld[1], ITEMS)) == C.key(got[1]))
    ok += bool(same)
stop.set()
print('OK' if ok == 4 else 'FAIL', ok)
