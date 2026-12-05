"""Charms and shards in MH Tri: the calculation shared by the app and the command line (no GUI, no printing).

Mystery, Shining and Timeworn Charms (items 440-442) and Rustshards / Ancient Shards (110, 111) turn into
equipment on the quest result screen, a few cycles after you press A, using channel 1 of ran_suu.
Channel 1 advances by one step every cycle of the game loop (30 per second, measured in Dolphin), so the
result only depends on the exact cycle the draws start: that cycle can be picked with Dolphin's frame advance.

Random number generator: ran_suu(ch): s = max(s,1) * 176 % 65363; every channel cycles through 5400 values.
"""
import struct

MOD, MUL = 65363, 176
# ran_suu channels (4 x u16) and the game-loop counter. PAL verified; NTSC-U derived (.data shift), not verified.
RING = {'eu': 0x8065AA78, 'us': 0x806585F8}
FRAME = {'eu': 0x8065AA6C, 'us': 0x806585EC}
LWB = {'eu': 0x80796D40, 'us': 0x80796D40 - 0x24C0}   # pointer to the loaded character (only for the name)
CHARMS = (440, 441, 442)
SHARDS = (110, 111)
DELAY = 4                                    # cycles between pressing A and the first draw (decomp; calibrate)
ANCIENT = {('SnS', 58), ('GS', 62), ('Hammer', 55), ('Lance', 64), ('Frame', 17),
           ('SnS', 62), ('GS', 66), ('Hammer', 59), ('Lance', 68), ('Frame', 18)}


def lcg(v):
    return ((v or 1) * MUL) % MOD


class Ring:
    """one ran_suu channel"""
    def __init__(self, v):
        self.v = v

    def __call__(self):
        self.v = lcg(self.v)
        return self.v


def advance(v, n):
    for _ in range(n):
        v = lcg(v)
    return v


def skill_pick(D, r, group, exclude):
    L = D['talisman']['groups'][group]
    at = L.index(exclude) if exclude and exclude in L else None
    if at is None:
        return L[r() % len(L)]
    return L[(at + r() % (len(L) - 1) + 1) % len(L)]


def talisman_roll(D, r, table):
    rows = D['talisman']['tables'][table]
    roll = r() % sum(x['w'] for x in rows)
    for row in rows:
        if roll < row['w']:
            break
        roll -= row['w']
    m = row['slot']
    if m <= 1:
        slots = m
    elif m == 2:
        slots = 2 if r() & 1 else 1
    else:
        slots = (3 if r() % 100 < 20 else 2) if r() & 1 else 1
    skills, n = [], slots
    if n < 3 and row['p1'] != 0 and row['g1']:
        skills.append((skill_pick(D, r, row['g1'] - 1, 0), row['p1']))
        n += 1
        if n < 3 and row['p2'] != 0 and row['g2']:
            skills.append((skill_pick(D, r, row['g2'] - 1, skills[-1][0]), row['p2']))
    return {'type': 'charm', 'id': row['id'], 'slots': slots, 'skills': skills}


def shard_roll(D, r, table):
    rows = D['shard']['tables'][table]
    roll = r() % sum(x['w'] for x in rows)
    for row in rows:
        if roll < row['w']:
            return {'type': 'weapon', 'kind': row['kind'], 'id': row['id'],
                    'ancient': (row['kind'], row['id']) in ANCIENT}
        roll -= row['w']


def appraise(D, v, items):
    """items: item ids (110, 111, 440-442) in delivery order; v = channel 1 just before the first draw."""
    r, out = Ring(v), []
    for it in items:
        out.append(shard_roll(D, r, it - 110) if it in SHARDS else talisman_roll(D, r, it - 440))
    return out


def describe(D, x, lang='en'):
    if x['type'] == 'weapon':
        row = next(w for t in D['shard']['tables'] for w in t if w['kind'] == x['kind'] and w['id'] == x['id'])
        return row['n'][lang]
    T = D['talisman']
    sk = ', '.join('%s %+d' % (T['skills'][str(i)][lang], p) for i, p in x['skills'])
    return '%s [%s]%s' % (T['names'][str(x['id'])][lang], 'O' * x['slots'] or '-', ' ' + sk if sk else '')


def item_name(D, it, lang='en'):
    return D['talisman']['charms'][str(it)][lang] if it in CHARMS else D['shard']['items'][str(it)][lang]


def skill_names(D, lang='en'):
    """[(skill id, name)] sorted by name, for the target filter"""
    return sorted(((int(k), v[lang]) for k, v in D['talisman']['skills'].items()), key=lambda x: x[1])


def wanted(target):
    """[(skill id, min points)] asked for; accepts the old single 'skill'/'points' form too"""
    sk = list(target.get('skills') or [])
    if target.get('skill'):
        sk.append((target['skill'], target.get('points', 1)))
    return [(i, p) for i, p in sk if i]


def matches(x, target):
    """target = {'slots': min slots, 'skills': [(skill id, min points), ...] (all on the same charm),
                 'ancient': ancient weapons only (shards)}"""
    if x['type'] == 'weapon':
        return x['ancient'] if target.get('ancient', True) else True
    if x['slots'] < target.get('slots', 0):
        return False
    have = dict(x['skills'])
    return all(have.get(i, -99) >= p for i, p in wanted(target))


def hit(results, target):
    """a draw is good when at least one of the delivered items matches the target"""
    return any(matches(x, target) for x in results)


def score(results, target):
    """how good a matching draw is: points in the wanted skills, then slots, then all positive points"""
    ids = {i for i, _ in wanted(target)}
    best = None
    for x in results:
        if not matches(x, target):
            continue
        if x['type'] == 'weapon':
            sc = (1, 0, 0)
        else:
            sc = (sum(p for i, p in x['skills'] if i in ids), x['slots'], sum(p for _, p in x['skills'] if p > 0))
        best = sc if best is None or sc > best else best
    return best


def key(results):
    """comparable identity of a draw"""
    return tuple((x['type'], x.get('id'), x.get('kind'), x.get('slots'), tuple(x.get('skills', ()))) for x in results)


LOOP = 5400
_SEQ = []
_v = 16
for _ in range(LOOP):
    _SEQ.append(_v)
    _v = lcg(_v)
_POS = {v: i for i, v in enumerate(_SEQ)}
_CACHE = {}


def loop_results(D, items):
    """results for every starting value of the 5400-value loop (cached per item list)"""
    k = tuple(items)
    if k not in _CACHE:
        _CACHE.clear()
        _CACHE[k] = [appraise(D, v, items) for v in _SEQ]
    return _CACHE[k]


def plan(D, ch1, items, target, delay=DELAY, limit=12, order='soon'):
    """What you get if you press A now and in the coming cycles (one full loop = 3 minutes).

    Pressing A when channel 1 is ch1 starts the draws `delay` cycles later, from advance(ch1, delay).
    order 'soon': good results in time order; 'best': each distinct good result once (its next occurrence),
    strongest first. Returns {'now', 'hits': [(cycles to wait, results)], 'count': good cycles in the loop,
    'best_points': {skill id: highest points it reaches with these items} (to explain impossible targets)}."""
    v = advance(ch1, delay)
    if v not in _POS:                                    # not on the usual loop: compute directly
        res = []
        for k in range(LOOP):
            res.append(appraise(D, v, items))
            v = lcg(v)
        p0, table = 0, res
    else:
        p0, table = _POS[v], loop_results(D, items)
    now = table[p0]
    hits, seen = [], set()
    for k in range(LOOP):
        r = table[(p0 + k) % LOOP]
        if hit(r, target):
            if order == 'best':
                kk = key([x for x in r if matches(x, target)])   # the same wanted item once, whatever comes with it
                if kk in seen:
                    continue
                seen.add(kk)
            hits.append((k, r))
    if order == 'best':
        hits.sort(key=lambda h: (tuple(-x for x in score(h[1], target)), h[0]))
    count, best_points = _stats(D, items, target, table)
    return {'now': now, 'hits': hits[:limit], 'count': count, 'best_points': best_points}


_STATS = {}


def _stats(D, items, target, table):
    """good cycles in the loop and the highest points of each wanted skill: they don't depend on the current
    cycle, so they are computed once per (items, target)"""
    k = (tuple(items), repr(sorted(target.items())), id(table))
    if k not in _STATS:
        if len(_STATS) > 64:
            _STATS.clear()
        count = sum(1 for r in table if hit(r, target))
        best = {i: max((p for r in table for x in r if x['type'] == 'charm' for j, p in x['skills'] if j == i),
                       default=None) for i, _ in wanted(target)}
        _STATS[k] = (count, best)
    return _STATS[k]


def from_live(mem):
    """{'ch1', 'frame', 'name'} from Dolphin's RAM, None if the region is unknown"""
    if mem.region not in RING:
        return None
    ch1 = mem.u16(RING[mem.region] + 2)
    name = None
    p = mem.u32(LWB[mem.region])
    if 0x90000000 <= p < 0x94000000 - 0x20:
        raw = mem.read(p + 3, 16).split(b'\0')[0]
        if raw and all(0x20 <= c < 0x7F or c >= 0xA0 for c in raw):
            name = raw.decode('latin-1')
    return {'ch1': ch1, 'frame': mem.u32(FRAME[mem.region]), 'name': name}


def from_block(block):
    """from a save: channel 1 as saved (the game restores it on load; it then advances every cycle)"""
    return {'ch1': struct.unpack('>4H', block[0x3920:0x3928])[1], 'frame': None, 'name': None, 'saved': True}


# ---------------------------------------------------------------- press timer (no frame advance)
#
# Dolphin runs the game loop very regularly (measured: 33.37 ms per cycle, 1.85 ms std dev; predicting a
# cycle 30 s ahead: 2.7 ms std dev). So instead of frame advance, a timer can tell you the exact moment to
# press A: the middle of the target cycle, minus your reaction/input latency. After the press, the draw is
# visible in RAM (channel 1 jumps by more than one step in a cycle), which tells how early or late you were.

import threading, time as _time


class CycleClock:
    """Maps game-loop cycles to wall-clock time, from the moments the cycle counter changes."""

    def __init__(self, keep=300):
        self.keep, self.edges = keep, []

    def add(self, t, frame):
        if self.edges and frame == self.edges[-1][1]:
            return                           # same cycle: nothing new
        if self.edges and (frame != self.edges[-1][1] + 1 or t - self.edges[-1][0] > 0.2):
            self.edges = []                  # pause, video or reload: start again
        self.edges.append((t, frame))
        del self.edges[:-self.keep]

    def ready(self):
        return len(self.edges) >= 30

    def predict(self, frame):
        """wall-clock time (time.perf_counter) when cycle `frame` starts"""
        e = self.edges
        n = len(e)
        mx = sum(f for _, f in e) / n
        my = sum(t for t, _ in e) / n
        sxx = sum((f - mx) ** 2 for _, f in e) or 1
        b = sum((f - mx) * (t - my) for t, f in e) / sxx
        return my + b * (frame - mx)

    def period(self):
        e = self.edges
        return (e[-1][0] - e[0][0]) / max(1, e[-1][1] - e[0][1])


class PressTimer:
    """Counts down to the moment to press A for a chosen result and checks afterwards when the draw happened.

    Runs its own sampling thread on its own Mem (dolphin_mem.attach), so it never shares a file handle with
    the caller. Read the public fields; they are updated by the thread.
      state: 'sync' (measuring the clock) -> 'count' (counting down) -> 'check' (waiting for the draw)
             -> 'done' (result in `pressed_cycle` / `error_cycles` / `error_ms`) or 'lost' (no draw seen)
    """

    def __init__(self, attach, D, items, target, delay=DELAY, latency_ms=0.0, lead=3.0, want=None):
        self.attach, self.D, self.items, self.target, self.want = attach, D, items, target, want
        self.delay, self.latency, self.lead = delay, latency_ms / 1000.0, lead
        self.state, self.press_at, self.target_cycle, self.results = 'sync', None, None, None
        self.pressed_cycle = self.error_cycles = self.error_ms = None
        self.stop = False
        self.clock = CycleClock()
        threading.Thread(target=self._run, daemon=True).start()

    def remaining(self):
        return None if self.press_at is None else self.press_at - _time.perf_counter()

    def _run(self):
        try:
            mem = self.attach()
            region = mem.region
            ring, frame_at = RING[region] + 2, FRAME[region]
            # 1. measure the clock
            while not self.stop and not self.clock.ready():
                self.clock.add(_time.perf_counter(), mem.u32(frame_at))
                _time.sleep(0.001)
            # 2. pick the first good result at least `lead` seconds away
            f, ch1 = mem.u32(frame_at), mem.u16(ring)
            period = self.clock.period()
            p = plan(self.D, ch1, self.items, self.target, self.delay, limit=LOOP)
            ok = (lambda r: key(r) == self.want) if self.want else (lambda r: True)
            pick = next(((k, r) for k, r in p['hits'] if k * period >= self.lead and ok(r)), None)
            if pick is None and self.want:                 # only too close: take it on the next loop
                pick = next(((k + LOOP, r) for k, r in p['hits'] if ok(r)), None)
            if pick is None:
                self.state = 'lost'
                return
            k, self.results = pick
            self.target_cycle = f + k
            self.ref = (f, ch1)
            self.state = 'count'
            while not self.stop:
                now = _time.perf_counter()
                self.clock.add(now, mem.u32(frame_at))
                start = self.clock.predict(self.target_cycle)
                self.press_at = start + period / 2 - self.latency
                if now > self.press_at + 0.05:
                    break
                _time.sleep(0.001)
            # 3. find the cycle where channel 1 stopped following one step per cycle: that is the draw
            self.state = 'check'
            deadline = _time.perf_counter() + 3.0
            f0, c0 = self.ref
            while not self.stop and _time.perf_counter() < deadline:
                fr, c = mem.u32(frame_at), mem.u16(ring)
                if c != advance(c0, (fr - f0) % 0x100000000):
                    drew = fr                                  # first cycle seen with extra draws
                    self.pressed_cycle = drew - self.delay
                    self.error_cycles = self.pressed_cycle - self.target_cycle
                    self.error_ms = self.error_cycles * period * 1000
                    self.state = 'done'
                    return
                _time.sleep(0.001)
            self.state = 'lost'
        except Exception:
            self.state = 'lost'
