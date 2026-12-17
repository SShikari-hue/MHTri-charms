#!/usr/bin/env python3
"""MHTri charms - what the charms and shards you deliver in Monster Hunter Tri will turn into, cycle by cycle,
and how many cycles to wait for the result you want.

Command-line twin of the app: same calculation (charms_core), same live reading of Dolphin's RAM.
Works on Windows, Linux and macOS, with Dolphin (Flatpak, installed or portable), for the European (RMHP08)
and North American (RMHE08) versions. Only Python 3 is needed.

  python charms_portable.py --items 442,442 --slots 2 --watch
        two Timeworn Charms, at least 2 slots, live list of the next good cycles
  python charms_portable.py --items 442 --skill "Attack" --points 5 --skill2 "Guard" --order best
        a Timeworn Charm with Attack +5 or more and any Guard bonus, the strongest ones first
  python charms_portable.py --items 110 --watch
        a Rustshard: the next cycles that give an ancient weapon
Items: 440 Mystery Charm, 441 Shining Charm, 442 Timeworn Charm, 110 Rustshard, 111 Ancient Shard
(names work too: mystery, shining, timeworn, rustshard, ancient).

How to use it (no cheats, no game changes, only Dolphin save states):
  The villagers draw from the same random generator at irregular times, so what pressing A gives a few
  seconds from now can't be computed from the generator alone. But a save state replays exactly, villagers
  included. So, with --watch or --timer running:
  1. on the quest result screen, equipment page, BEFORE pressing A, make a save state (Shift+F1);
  2. let the game run without pressing anything: the tool records every cycle (up to the screen's 2 minutes);
  3. load the state (F1): the list is now exact, cycle by cycle.
  --timer   then counts down to the moment to press A for the next good result (beeps at -2, -1, 0 s); after
            the press it reads on which cycle the game saw A and when the draw happened, and tells you how
            early or late you were and the --latency value to use next time.
  or        pause, frame-advance until the result shows "NOW", then hold A and advance one more frame.
  The charms on the result screen are read from the game; --items is only used elsewhere.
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
        self.trk = None                         # cc.Tracker: records channel 1 cycle by cycle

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
                if self.trk is None or not self.trk.alive:
                    self.trk = cc.Tracker(attach)
                f, ch1, line = self.trk.snapshot()
                if f is not None:
                    st['frame'], st['ch1'] = f, ch1
                st['line'] = line
                st['rec'] = len(self.trk.line) if self.trk.line else 0
                st['drew'] = self.trk.last_draw()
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


def attach():
    m = dm.attach()
    if m is None:
        raise RuntimeError('Dolphin is not running the game')
    return m


def plan_for(st, a, target, items, limit):
    """exact plan from the replayed timeline when there is one, otherwise the estimate"""
    D = data()
    if st.get('line'):
        p = cc.timeline_plan(D, st['line'], st['frame'], items, target, a.delay, limit=limit, order=a.order)
        p['exact'] = True
    else:
        p = cc.plan(D, st['ch1'], items, target, a.delay, limit=limit, order=a.order)
        p['exact'] = False
    return p


def show(st, a, target, items):
    D = data()
    if st.get('delivered'):
        items = st['delivered']
    who = ('  ·  ' + st['name']) if st.get('name') else ''
    print(INK('● ' + st['source'], GREEN if not st.get('saved') else DIM) + who)
    if st.get('saved'):
        print(INK('This tool works live: channel 1 changes 30 times a second. Start the game in Dolphin; the '
                  'results below start from the saved value, i.e. right after loading.', DIM))
        print(INK('Channel 1 in the save = %d' % st['ch1'], DIM))
    else:
        print(INK('Channel 1 = %d  ·  cycle %d' % (st['ch1'], st['frame']), DIM))
        if st.get('line'):
            n = max(st['line']) - st['frame']
            print(INK('State loaded: exact results for the next %d cycles (%.0f s).' % (n, n / 30.0), GREEN))
        else:
            print(INK('Recording: %d cycles on this timeline. Make a save state on the result screen before pressing '
                      'A, let it run, then load it: the results become exact.' % st.get('rec', 0), ORANGE))
    print(INK('Items%s: %s   delay: %d cycles' % (' (read from the game)' if st.get('delivered') else '',
                                                 ', '.join(cc.item_name(D, i) for i in cc.game_order(items)),
                                                 a.delay), DIM))
    desc = lambda res: '  ·  '.join(cc.describe(D, x) for x in res)
    if st.get('drew'):
        f, v, press = st['drew']
        print(INK('Last draw on cycle %d%s' % (f, (': ' + desc(cc.appraise(D, v, items))) if v is not None else '.'),
                  DIM))
        if press is not None:
            print(INK('  A pressed on cycle %d: the draw came %d cycles later%s' % (
                press, f - press, '' if f - press == a.delay else ' (use --delay %d)' % (f - press)),
                GREEN if f - press == a.delay else ORANGE))
    p = plan_for(st, a, target, items, a.count)
    print()
    print(INK('If you press A on this cycle:', DIM))
    print('  ' + (INK(desc(p['now']), GOLD if cc.hit(p['now'], target) else BOLD) if p['now'] else '?'))
    print()
    print(INK('Good results%s%s:' % (' (exact)' if p['exact'] else ' (ESTIMATE: villagers shift it, see above)',
                                     ' (strongest first)' if a.order == 'best' else ''), BOLD))
    if p['exact']:
        if not p['hits']:
            print('  No good result in the recorded cycles: let it record longer or widen the target.')
        if p['unsure']:
            print(INK('  %d cycles skipped: a villager used the generator on them.' % p['unsure'], DIM))
    elif p['count']:
        print(INK('  %d good cycles out of 5400 (one every %.1f s on average). --timer --pick N times result N.' % (
            p['count'], 180.0 / p['count']), DIM))
    else:
        names = dict(cc.skill_names(D))
        need = dict(target['skills'])
        why = ['%s reaches %+d at most' % (names[i], bp) if bp is not None else '%s never comes out' % names[i]
               for i, bp in p['best_points'].items() if bp is None or bp < need[i]]
        if not why and need:
            why = ['they never come out together on one charm']
        print('  ' + ('These items never give it: %s.' % '; '.join(why) if why else
                      'No good result in a full loop (3 minutes): widen the target.'))
    for n, (k, res) in enumerate(p['hits'], 1):
        when = INK('%-15s' % 'NOW', GOLD) if k == 0 else \
            INK('%-15s' % ('in %d cycle%s' % (k, '' if k == 1 else 's')), ORANGE if k <= 30 else DIM)
        secs = '' if k == 0 else ('%.1fs' % (k / 30.0) if k < 1800 else '%d:%02d' % divmod(round(k / 30), 60))
        at = ('cycle %d ' % (st['frame'] + k)) if p['exact'] else ''
        print('  %2d. %s %6s  %s%s' % (n, when, secs, at, desc(res)))


def watch(a, src, target, items):
    last = None
    while True:
        st, msg = src.read()
        key = (st['ch1'], st.get('frame'), st.get('saved'), bool(st.get('line'))) if st else msg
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


def run_timer(a, target, items):
    D = data()
    try:
        if dm.attach() is None:
            sys.exit('--timer needs the game running in Dolphin.')
    except PermissionError:
        sys.exit('macOS does not allow reading Dolphin\'s memory: run this with sudo.')
    trk = cc.Tracker(attach)
    print('Recording. On the result screen (equipment page, before pressing A): make a save state, let the game '
          'run, then load the state. Waiting for the reload...', flush=True)
    try:
        while True:
            f, ch1, line = trk.snapshot()
            if line and max(line) - f > a.lead * 30 + a.delay + 2:
                break
            time.sleep(0.05)
        st = cc.from_live(attach())
        if st.get('delivered'):
            items = st['delivered']
        p = cc.timeline_plan(D, line, f, items, target, a.delay, limit=10 ** 6, order=a.order)
        far = [(f + k, r) for k, r in p['hits'] if k >= a.lead * 30]
        if a.pick:
            if not 1 <= a.pick <= len(p['hits']):
                sys.exit('--pick must be between 1 and %d' % len(p['hits']))
            k, r = p['hits'][a.pick - 1]
            pick = (f + k, r)
        elif far:
            pick = far[0]
        else:
            sys.exit('No good result in the recorded cycles: let it record longer or widen the target.')
    except KeyboardInterrupt:
        return
    tm = cc.PressTimer(trk, pick[0], pick[1], a.delay, a.latency)
    print('Measuring Dolphin\'s clock...', flush=True)
    beeps = set()
    try:
        while tm.state == 'sync':
            time.sleep(0.01)
        if tm.state == 'count':
            print('Target: ' + INK('  ·  '.join(cc.describe(D, x) for x in tm.results), GOLD))
        while tm.state == 'count':
            r = tm.remaining()
            if r is not None:
                bell = ''
                for b in (2, 1, 0):
                    if r <= b and b not in beeps:
                        beeps.add(b)
                        bell = '\a'
                width = 40
                pos = max(0, min(width, int(round(width - r * width / 2.0))))
                bar = '[' + '=' * pos + '>' + ' ' * (width - pos) + '|]'
                txt = ('Press A in %6.3f s ' % r) if r > 0 else INK('NOW!            ', GOLD)
                print('\r' + txt + bar + bell, end='', flush=True)
            time.sleep(0.01)
        print()
        while tm.state == 'check':
            time.sleep(0.01)
    except KeyboardInterrupt:
        tm.stop = True
        return
    if tm.state == 'done' and tm.error_cycles == 0:
        print(INK('Got it! The draw happened on the right cycle.', GREEN))
    elif tm.state == 'done':
        n = abs(tm.error_cycles)
        lat = int(round(a.latency + tm.error_ms * 0.7))
        print(INK('You pressed %d cycle%s %s (%+d ms). Next time use --latency %d.' % (
            n, '' if n == 1 else 's', 'late' if tm.error_cycles > 0 else 'early', tm.error_ms, lat), RED))
    else:
        print('No draw seen: were you on the result screen, and did you press A?')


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
    ap.add_argument('--skill2', help='a second wanted skill, on the same charm')
    ap.add_argument('--points2', type=int, default=1, help='minimum points in --skill2 (default 1)')
    ap.add_argument('--order', choices=('soon', 'best'), default='soon', help='list the soonest or the strongest first')
    ap.add_argument('--pick', type=int, help='--timer: time result N of the list instead of the first one')
    ap.add_argument('--any-weapon', action='store_true', help='for shards, accept any weapon (default: ancient only)')
    ap.add_argument('--delay', type=int, default=cc.DELAY, help='cycles between pressing A and the draw (default 4)')
    ap.add_argument('--count', type=int, default=8, help='how many good results to list (default 8)')
    ap.add_argument('--watch', action='store_true', help='stay open and update live')
    ap.add_argument('--timer', action='store_true', help='count down to the moment to press A (live only)')
    ap.add_argument('--latency', type=int, default=0, help='your reaction/input latency in ms for --timer')
    ap.add_argument('--lead', type=float, default=3.0, help='--timer: seconds of countdown at least (default 3)')
    ap.add_argument('--seed', type=int, help='channel 1 value read by hand (Dolphin: u16 at 0x8065AA7A)')
    ap.add_argument('--save', help='save file to read channel 1 from when the game is not running')
    ap.add_argument('--dolphin', help='folder to search for saves')
    ap.add_argument('--no-live', action='store_true', help='ignore the running game')
    a = ap.parse_args(argv)
    items = parse_items(a.items)
    if not items:
        sys.exit('no items given')
    skills = [(parse_skill(a.skill), a.points), (parse_skill(a.skill2), a.points2)]
    target = {'slots': a.slots, 'skills': [x for x in skills if x[0]], 'ancient': not a.any_weapon}
    if a.seed is not None:
        return show({'ch1': a.seed, 'frame': 0, 'source': 'Channel 1 = %d (entered by hand)' % a.seed}, a, target, items)
    src = Source(a)
    if a.timer:
        return run_timer(a, target, items)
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
