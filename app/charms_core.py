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


def matches(x, target):
    """target = {'slots': min slots, 'skill': skill id or None, 'points': min points, 'ancient': bool}"""
    if x['type'] == 'weapon':
        return x['ancient'] if target.get('ancient', True) else True
    if x['slots'] < target.get('slots', 0):
        return False
    sk = target.get('skill')
    if sk:
        return any(i == sk and p >= target.get('points', 1) for i, p in x['skills'])
    return True


def hit(results, target):
    """a draw is good when at least one of the delivered items matches the target"""
    return any(matches(x, target) for x in results)


def plan(D, ch1, items, target, delay=DELAY, horizon=5400, limit=12):
    """What you get if you press A now and in the next cycles.

    Returns {'now': results if A is pressed on this cycle, 'hits': [(cycles to wait, results)] up to `limit`}.
    Pressing A when channel 1 is ch1 starts the draws `delay` cycles later, from advance(ch1, delay)."""
    v = advance(ch1, delay)
    now = appraise(D, v, items)
    hits = []
    for k in range(horizon):
        res = now if k == 0 else appraise(D, v, items)
        if hit(res, target):
            hits.append((k, res))
            if len(hits) >= limit:
                break
        v = lcg(v)
    return {'now': now, 'hits': hits}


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
