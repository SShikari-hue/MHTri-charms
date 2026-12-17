"""Charms and shards in MH Tri: the calculation shared by the app and the command line (no GUI, no printing).

Mystery, Shining and Timeworn Charms (items 440-442) and Rustshards / Ancient Shards (110, 111) turn into
equipment on the quest result screen, a few cycles after you press A, using channel 1 of ran_suu.
Channel 1 advances by one step every cycle of the game loop (30 per second, measured in Dolphin), so the
result only depends on the exact cycle the draws start: that cycle can be picked with Dolphin's frame advance.

Random number generator: ran_suu(ch): s = max(s,1) * 176 % 65363; every channel cycles through 5400 values.
"""
import struct

MOD, MUL = 65363, 176
# ran_suu channels (4 x u16) and the game-loop counter (system_w +0x18 / +0x0C: the loop increments the counter and
# draws channel 1 once per cycle, mh3_pad). PAL verified in Dolphin; NTSC-U checked against its main.dol.
RING = {'eu': 0x8065AA78, 'us': 0x806585F8}
FRAME = {'eu': 0x8065AA6C, 'us': 0x806585EC}
LWB = {'eu': 0x80796D40, 'us': 0x80796D40 - 0x24C0}   # pointer to the loaded character (only for the name)
# quest result work (get_qResult_work): the delivered pieces are 0x28 (id u16, count s16) pairs at +0x304.
# NTSC-U from the decomp (RMHE08), PAL from the same accessor in the PAL main.dol.
QRESULT = {'eu': 0x8066C668, 'us': 0x8066A1E8}
# player 1's menu buttons (Psw[0] +0x2C0: held word); the result screen confirms with bit 0x10 (A)
PAD = {'eu': 0x8065B7D0 + 0x2C0, 'us': 0x80659350 + 0x2C0}
CONFIRM = 0x10
CHARMS = (440, 441, 442)
SHARDS = (110, 111)
DELAY = 4                                    # cycles between the cycle that reads A and the draws (decomp)
# The game reads the pad at the start of a cycle: A pressed while the cycle counter shows F (or held while you
# frame-advance from F) is seen on cycle F + 1, and the draws happen on cycle F + 1 + DELAY.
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


def game_order(items):
    """The result screen keeps one (id, count) pair per item id, in order of first delivery, and appraises
    pair by pair: [440, 441, 440] is appraised as [440, 440, 441]."""
    out = []
    for it in items:
        if it not in out:
            out.append(it)
    return [it for it in out for _ in range(items.count(it))]


def appraise(D, v, items):
    """items: item ids (110, 111, 440-442) in delivery order; v = channel 1 just before the first draw."""
    r, out = Ring(v), []
    for it in game_order(items):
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

    Pressing A on the cycle where channel 1 is ch1 starts the draws on cycle +1+delay, from advance(ch1, 1 + delay)
    (if no villager draws in between: an estimate).
    order 'soon': good results in time order; 'best': each distinct good result once (its next occurrence),
    strongest first. Returns {'now', 'hits': [(cycles to wait, results)], 'count': good cycles in the loop,
    'best_points': {skill id: highest points it reaches with these items} (to explain impossible targets)}."""
    v = advance(ch1, 1 + delay)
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
    return {'ch1': ch1, 'frame': mem.u32(FRAME[mem.region]), 'name': name, 'delivered': delivered(mem)}


def delivered(mem):
    """the charms and shards on the current quest result, in the game's order ([] when there are none)"""
    if mem.region not in QRESULT:
        return []
    raw = mem.read(QRESULT[mem.region] + 0x304, 0xA0)
    out = []
    for i in range(0, 0xA0, 4):
        it, n = struct.unpack('>Hh', raw[i:i + 4])
        if n < 0:
            break
        if it in CHARMS + SHARDS and 0 < n <= 99:
            out += [it] * n
    return out


def from_block(block):
    """from a save: channel 1 as saved (the game restores it on load; it then advances every cycle)"""
    return {'ch1': struct.unpack('>4H', block[0x3920:0x3928])[1], 'frame': None, 'name': None, 'saved': True}


# ---------------------------------------------------------------- timelines (what really happens, frame by frame)
#
# Channel 1 does NOT advance exactly one step per cycle in town or on the result screen: the villagers' AI
# draws from it too (measured in Loc Lac: 7 cycles out of 449 advanced by 2). So a result a few seconds ahead
# can't be predicted from the generator alone. But Dolphin replays a save state exactly (checked: 746 of 746
# frames identical after two loads), villagers included. So the app records channel 1 at every cycle while
# the game runs, and after you load the state again it knows, frame by frame, what pressing A will give.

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


class Tracker:
    """Samples the cycle counter and channel 1 every millisecond in its own thread (on its own Mem) and keeps
    timelines: {frame: channel 1 at the end of that cycle}. A save state reloaded later replays one of them.

    Public fields (read them, the thread writes them): frame, ch1, line (the timeline being replayed, a dict),
    replaying (True when the current frame is already in `line` with the same value, i.e. the future frames of
    `line` are known), drew (frame of the last draw seen: channel 1 left a known timeline), clock, alive."""

    MAX = 40000                                 # frames kept over all timelines (~22 minutes)

    def __init__(self, attach):
        self.attach = attach
        self.lines = []
        self.line = None
        self.frame = self.ch1 = None
        self.replaying = False
        self.drew = None                        # (frame, value the timeline had there)
        self.presses = []                       # frames on which A went down (as the game saw it)
        self.clock = CycleClock()
        self.alive, self.stop = True, False
        self.lock = threading.Lock()
        threading.Thread(target=self._run, daemon=True).start()

    def _close(self, f, v):
        """frame f ended with channel 1 = v"""
        ln = self.line
        if ln is not None and f in ln:
            if ln[f] == v:
                self.replaying = (f + 1) in ln
                return
            self.drew = (f, ln[f])              # left a known timeline: a draw (or another state)
        elif ln is not None and (f - 1) in ln and max(ln) == f - 1:
            ln[f] = v                           # extends the current timeline
            self.replaying = False
            return
        # find a timeline that has this frame with this value, else start a new one
        for cand in sorted(self.lines, key=len, reverse=True):
            if cand.get(f) == v:
                self.line = cand
                self.replaying = (f + 1) in cand
                return
        self.line = {f: v}
        self.lines.append(self.line)
        self.replaying = False
        while sum(map(len, self.lines)) > self.MAX and len(self.lines) > 1:
            self.lines.remove(min((x for x in self.lines if x is not self.line), key=len))

    def _run(self):
        try:
            mem = self.attach()
            ring, frame_at, pad = RING[mem.region] + 2, FRAME[mem.region], PAD[mem.region]
            cur = val = None
            held = 0
            while not self.stop:
                f = mem.u32(frame_at)
                v = mem.u16(ring)
                h = mem.u16(pad) & CONFIRM
                if mem.u32(frame_at) != f:
                    continue                    # the cycle changed while reading
                now = _time.perf_counter()
                with self.lock:
                    if f != cur:
                        if cur is not None and f == cur + 1:
                            self._close(cur, val)
                        elif cur is not None:
                            # a jump (state loaded, or Dolphin skipped frames): the frame we left is closed,
                            # and the new one is checked as soon as it ends
                            self._close(cur, val)
                            self.replaying = False
                        self.clock.add(now, f)
                        cur = f
                    val = v                     # the last value seen in a cycle is its end value
                    if h and not held:
                        self.presses.append(f)
                        del self.presses[:-20]
                    held = h
                    self.frame, self.ch1 = f, v
                _time.sleep(0.001)
        except Exception:
            pass
        self.alive = False

    def last_draw(self):
        """(frame, channel 1 the draws started from or None if uncertain, frame A was pressed on or None) of
        the last draw seen, or None"""
        with self.lock:
            if not self.drew:
                return None
            f, v = self.drew
            line = next((l for l in self.lines if l.get(f) == v), None)
            press = next((p for p in reversed(self.presses) if f - 30 <= p <= f), None)
            return f, (draw_value(line, f) if line else None), press

    def snapshot(self):
        """(frame, ch1, the replayed timeline or None)"""
        with self.lock:
            return self.frame, self.ch1, (dict(self.line) if self.replaying and self.line else None)


def draw_value(line, d):
    """Channel 1 when the draws of cycle d start, from a timeline recorded without pressing A: exact when
    that cycle advanced the channel by just its own step (no villager drew in it), None otherwise."""
    if d in line and d - 1 in line and lcg(line[d - 1]) == line[d]:
        return line[d]
    return None


def timeline_plan(D, line, frame, items, target, delay=DELAY, limit=12, order='soon'):
    """Exact results from a recorded timeline, for pressing A on frame `frame` + k.

    Pressing A while the cycle counter shows F (the game sees it on F + 1) gives the draws of cycle
    F + 1 + delay. Returns
    {'now': results or None, 'hits': [(k, results)], 'known': how many frames ahead are known,
     'unsure': frames whose draw cycle had villager draws (skipped)}."""
    last = max(line)
    known = max(0, last - delay - frame)
    now = None
    hits, seen, unsure = [], set(), 0
    for k in range(known):
        v = draw_value(line, frame + k + 1 + delay)
        if v is None:
            unsure += 1
            continue
        r = appraise(D, v, items)
        if k == 0:
            now = r
        if hit(r, target):
            if order == 'best':
                kk = key([x for x in r if matches(x, target)])
                if kk in seen:
                    continue
                seen.add(kk)
            hits.append((k, r))
    if order == 'best':
        hits.sort(key=lambda h: (tuple(-x for x in score(h[1], target)), h[0]))
    return {'now': now, 'hits': hits[:limit], 'known': known, 'unsure': unsure}


# ---------------------------------------------------------------- press timer (no frame advance)
#
# Dolphin runs the game loop very regularly (measured: 33.37 ms per cycle, 1.85 ms std dev; predicting a
# cycle 30 s ahead: 2.7 ms std dev). So instead of frame advance, a timer can tell you the exact moment to
# press A: the middle of the target frame, minus your reaction/input latency. The target is a frame of the
# replayed timeline, so the villagers' draws don't matter. After the press the draw shows up as channel 1
# leaving the timeline, which tells how early or late the press was.

class PressTimer:
    """Counts down to the middle of cycle `target` (the cycle counter value during which to press A; the game
    sees the press on target + 1) using the tracker's clock.
      state: 'sync' -> 'count' -> 'check' -> 'done' (pressed_cycle / error_cycles / error_ms) or 'lost'"""

    def __init__(self, tracker, target, results, delay=DELAY, latency_ms=0.0):
        self.tk, self.target_cycle, self.results = tracker, target, results
        self.delay, self.latency = delay, latency_ms / 1000.0
        self.state, self.press_at = 'sync', None
        self.pressed_cycle = self.error_cycles = self.error_ms = self.drew_cycle = None
        self.stop = False
        threading.Thread(target=self._run, daemon=True).start()

    def remaining(self):
        return None if self.press_at is None else self.press_at - _time.perf_counter()

    def _run(self):
        tk = self.tk
        try:
            while not self.stop and not tk.clock.ready():
                _time.sleep(0.005)
            self.state = 'count'
            drew0 = tk.drew
            while not self.stop:
                with tk.lock:
                    if not tk.clock.ready():
                        self.state = 'lost'
                        return
                    period = tk.clock.period()
                    self.press_at = tk.clock.predict(self.target_cycle) + period / 2 - self.latency
                if _time.perf_counter() > self.press_at + 0.05:
                    break
                _time.sleep(0.001)
            self.state = 'check'
            deadline = _time.perf_counter() + 3.0
            while not self.stop and _time.perf_counter() < deadline:
                if tk.drew is not drew0 and tk.drew is not None:
                    ld = tk.last_draw()
                    self.drew_cycle = ld[0]
                    # pressed_cycle: the cycle the press happened in (the game saw it one later)
                    self.pressed_cycle = (ld[2] if ld[2] is not None else ld[0] - self.delay) - 1
                    self.error_cycles = self.pressed_cycle - self.target_cycle
                    self.error_ms = self.error_cycles * period * 1000
                    self.state = 'done'
                    return
                _time.sleep(0.002)
            self.state = 'lost'
        except Exception:
            self.state = 'lost'
