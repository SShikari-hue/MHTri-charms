#!/usr/bin/env python3
"""MHTri charms - what the charms and shards you deliver in Monster Hunter Tri will turn into, cycle by cycle,
and how many cycles to wait for the result you want.

Command-line twin of the app: same calculation (charms_core.plan), same live reading of Dolphin's RAM.
Works on Windows, Linux and macOS, with Dolphin (Flatpak, installed or portable), for the European (RMHP08)
and North American (RMHE08) versions. Only Python 3 is needed.

  python charms_portable.py --items 442,442 --slots 2 --watch
        two Timeworn Charms, at least 2 slots, live list of the next good cycles
  python charms_portable.py --items 442 --skill "Evade" --points 5
        a Timeworn Charm with at least +5 in a skill whose name contains "Evade"
  python charms_portable.py --items 110 --watch
        a Rustshard: the next cycles that give an ancient weapon
Items: 440 Mystery Charm, 441 Shining Charm, 442 Timeworn Charm, 110 Rustshard, 111 Ancient Shard
(names work too: mystery, shining, timeworn, rustshard, ancient).

How to use it without cheats or game changes: on the quest result screen (equipment page) make a Dolphin save
state and pause. Frame-advance until the result you want shows "NOW", then hold A and advance one more frame.
If you get something else, load the state: the difference tells you how to set --delay.
"""
import argparse, json, os, sys, time

import charms_core as cc
import dolphin_mem as dm
import dolphin_save as ds

DATA = None          # the portable file fills this in; from source it is read from ../data/charms.json
NAMES = {'mystery': 440, 'shining': 441, 'timeworn': 442, 'rustshard': 110, 'rust': 110, 'ancient': 111}


def data():
    global DATA
    if DATA is None:
        here = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(here, '..', 'data', 'charms.json'), encoding='utf-8') as f:
            DATA = json.load(f)
    return DATA


class Ink:
    """ANSI colours when writing to a terminal (Windows 10+ too), plain text otherwise."""
    def __init__(self):
        self.on = sys.stdout.isatty() and not os.environ.get('NO_COLOR')
        if self.on and os.name == 'nt':
            os.system('')

    def __call__(self, text, code):
        return '\033[%sm%s\033[0m' % (code, text) if self.on else text


INK = Ink()
GOLD, DIM, BOLD, RED, GREEN, ORANGE = '1;33', '2', '1', '31', '32', '33'


def clear():
    if sys.stdout.isatty():
        os.system('cls') if os.name == 'nt' else print('\033[2J\033[H', end='')


def parse_items(text):
    out = []
    for part in text.split(','):
        part = part.strip().lower()
        if not part:
            continue
        it = int(part) if part.isdigit() else NAMES.get(part)
        if it not in cc.CHARMS + cc.SHARDS:
            sys.exit('unknown item: %s (use 440, 441, 442, 110, 111 or a name)' % part)
        out.append(it)
    return out


def parse_skill(text):
    if not text:
        return None
    found = [(i, n) for i, n in cc.skill_names(data()) if text.lower() in n.lower()]
    if not found:
        sys.exit('no skill matches "%s"' % text)
    exact = [f for f in found if f[1].lower() == text.lower()]
    if len(found) > 1 and not exact:
        sys.exit('"%s" matches several skills: %s' % (text, ', '.join(n for _, n in found)))
    return (exact or found)[0][0]


class Source:
    """Live RAM if Dolphin is running the game, otherwise channel 1 as stored in a save file."""

    def __init__(self, a):
        self.a, self.mem, self.mac_denied = a, None, False

    def read(self):
        if self.mem and not self.mem.alive():
            self.mem.close()
            self.mem = None
        if self.mem is None and not self.a.no_live:
            try:
                self.mem = dm.attach()
            except PermissionError:
                self.mac_denied = True
            except Exception:
                self.mem = None
        if self.mem:
            st = cc.from_live(self.mem)
            if st:
                st['source'] = 'Live from Dolphin (%s)' % self.mem.game.decode()
                return st, None
        path = self.a.save or (lambda s: s[0]['path'] if s else None)(
            ds.find_saves_in(self.a.dolphin) if self.a.dolphin else ds.find_saves())
        if not path:
            return None, 'Dolphin is not running Monster Hunter Tri and no save was found.'
        try:
            info = ds.read_file(path)
        except (OSError, ValueError) as e:
            return None, 'Cannot read %s (%s).' % (path, e)
        st = cc.from_block(ds.slot_block(info['data'], info['current']))
        st['source'] = 'Save file %s' % path
        return st, None


def show(st, a, target, items):
    D = data()
    who = ('  ·  ' + st['name']) if st.get('name') else ''
    print(INK('● ' + st['source'], GREEN if not st.get('saved') else DIM) + who)
    if st.get('saved'):
        print(INK('This tool works live: channel 1 changes 30 times a second. Start the game in Dolphin; the '
                  'results below start from the saved value, i.e. right after loading.', DIM))
        print(INK('Channel 1 in the save = %d' % st['ch1'], DIM))
    else:
        print(INK('Channel 1 = %d  ·  cycle %d' % (st['ch1'], st['frame']), DIM))
    print(INK('Items: %s   delay: %d cycles' % (', '.join(cc.item_name(D, i) for i in items), a.delay), DIM))
    p = cc.plan(D, st['ch1'], items, target, a.delay, limit=a.count)
    desc = lambda res: '  ·  '.join(cc.describe(D, x) for x in res)
    print()
    print(INK('If you press A on this cycle:', DIM))
    print('  ' + INK(desc(p['now']), GOLD if cc.hit(p['now'], target) else BOLD))
    print()
    print(INK('Next good results:', BOLD))
    if not p['hits']:
        print('  No good result in a full loop (3 minutes): widen the target.')
    for k, res in p['hits']:
        when = INK('%-15s' % 'NOW', GOLD) if k == 0 else \
            INK('%-15s' % ('in %d cycle%s' % (k, '' if k == 1 else 's')), ORANGE if k <= 30 else DIM)
        print('  %s %s  %s' % (when, '%6s' % ('' if k == 0 else '%.1fs' % (k / 30.0)), desc(res)))


def watch(a, src, target, items):
    last = None
    while True:
        st, msg = src.read()
        key = (st['ch1'], st.get('saved')) if st else msg
        if key != last:
            last = key
            clear()
            if st:
                show(st, a, target, items)
                print(INK('\nUpdates live; pause Dolphin and frame-advance to pick the cycle.  Ctrl+C to quit.', DIM),
                      flush=True)
            else:
                print(msg, flush=True)
        time.sleep(0.25 if src.mem else 1)


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors='replace')
        except Exception:
            pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--items', default='442', help='items you deliver, in order (e.g. 442,442,110)')
    ap.add_argument('--slots', type=int, default=0, choices=(0, 1, 2, 3), help='minimum charm slots')
    ap.add_argument('--skill', help='wanted skill (English name or part of it)')
    ap.add_argument('--points', type=int, default=1, help='minimum points in --skill (default 1)')
    ap.add_argument('--any-weapon', action='store_true', help='for shards, accept any weapon (default: ancient only)')
    ap.add_argument('--delay', type=int, default=cc.DELAY, help='cycles between pressing A and the draw (default 4)')
    ap.add_argument('--count', type=int, default=8, help='how many good results to list (default 8)')
    ap.add_argument('--watch', action='store_true', help='stay open and update live')
    ap.add_argument('--seed', type=int, help='channel 1 value read by hand (Dolphin: u16 at 0x8065AA7A)')
    ap.add_argument('--save', help='save file to read channel 1 from when the game is not running')
    ap.add_argument('--dolphin', help='folder to search for saves')
    ap.add_argument('--no-live', action='store_true', help='ignore the running game')
    a = ap.parse_args(argv)
    items = parse_items(a.items)
    if not items:
        sys.exit('no items given')
    target = {'slots': a.slots, 'skill': parse_skill(a.skill), 'points': a.points, 'ancient': not a.any_weapon}
    if a.seed is not None:
        return show({'ch1': a.seed, 'frame': 0, 'source': 'Channel 1 = %d (entered by hand)' % a.seed}, a, target, items)
    src = Source(a)
    if a.watch:
        try:
            watch(a, src, target, items)
        except KeyboardInterrupt:
            pass
        return
    st, msg = src.read()
    if not st:
        sys.exit(msg)
    show(st, a, target, items)


if __name__ == '__main__':
    main()
