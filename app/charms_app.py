#!/usr/bin/env python3
"""MHTri charms: what the charms and shards you deliver will turn into, cycle by cycle, read live from Dolphin,
and how many cycles to wait for the result you want. The calculation is in charms_core.py, shared with the
command-line version.
"""
import json, os, tkinter as tk
from tkinter import ttk

import charms_core as cc
import dolphin_mem
import ui_kit


def dm_attach():
    """a separate Mem for the timer thread (the window keeps its own)"""
    m = dolphin_mem.attach()
    if m is None:
        raise RuntimeError('Dolphin is not running the game')
    return m

TEXT = {
    'it': {
        'items': 'Oggetti da consegnare (in ordine)', 'clear': 'Svuota', 'none_yet': 'nessuno: aggiungine almeno uno',
        'target': 'Cosa cerchi', 'slots': 'Slot minimi', 'skill': 'Abilità', 'skill2': 'e abilità', 'any': 'qualsiasi',
        'none': 'nessuna', 'points': 'punti ≥', 'order': 'Ordine', 'soon': 'più vicini', 'best': 'migliori',
        'count': '%d cicli buoni su 5400 (uno ogni %.1f s in media).', 'click': 'Clicca un risultato per avviare il timer su quello.',
        'impossible': 'Con questi oggetti non esce mai: %s.', 'max_pts': '%s arriva al massimo a %+d',
        'never': '%s non esce mai', 'combo': 'insieme sullo stesso amuleto non escono mai',
        'ancient': 'Solo armi antiche (dai frammenti)', 'delay': 'Cicli fra A e l\'estrazione',
        'live_ch': 'Canale 1 = %d  ·  ciclo %d', 'saved_ch': 'Canale 1 nel salvataggio = %d',
        'now': 'Se premi A in questo ciclo', 'next': 'Risultati buoni',
        'in': 'fra %d cicli', 'in1': 'fra 1 ciclo', 'in_s': '(%.1f s)', 'now_hit': 'ADESSO', 'no_hit': 'Nessun risultato buono in un giro intero (3 minuti): allarga l\'obiettivo.',
        'need_live': 'Questo strumento serve dal vivo: il canale 1 cambia 30 volte al secondo. Avvia Monster Hunter Tri '
                     'in Dolphin; qui sotto vedi i risultati a partire dal valore salvato, cioè subito dopo il caricamento.',
        'timer': 'Avvia il timer', 'latency': 'la tua latenza: %d ms', 'reset': 'azzera',
        't_sync': 'Misuro l\'orologio di Dolphin…', 't_count': 'Premi A fra', 't_now': 'ORA!',
        't_target': 'Obiettivo: %s', 't_check': 'Controllo quando è avvenuta l\'estrazione…',
        't_ok': 'Preso! Estrazione nel ciclo giusto.',
        't_err': 'Hai premuto %d %s %s (%+d ms). Latenza corretta a %d ms: riprova.',
        't_early': 'in anticipo', 't_late': 'in ritardo', 't_cyc1': 'ciclo', 't_cycn': 'cicli',
        't_lost': 'Nessuna estrazione vista: eri sulla schermata dei risultati e hai premuto A?',
        't_close': 'Chiudi',
        'what': 'Cosa fare',
        'h0': 'Senza fermare il gioco: premi "Avvia il timer" e premi A quando la barra tocca la linea (anche i bip '
              'aiutano). Dopo ogni prova l\'app misura il tuo anticipo o ritardo e si corregge.',
        'h1': 'Arriva alla schermata dei risultati della quest, sulla pagina dell\'equipaggiamento, e fai uno stato salvato '
              '(Maiusc+F1). Metti in pausa Dolphin.',
        'h2': 'Scegli un risultato qui sotto e avanza di un fotogramma alla volta (tasto "Frame Advance") finché "fra N cicli" '
              'arriva a 0 e la riga diventa ADESSO. Poi tieni premuto A e avanza ancora di un fotogramma.',
        'h3': 'Se esce altro, ricarica lo stato (F1): il risultato ottenuto dice di quanti cicli correggere "Cicli fra A e '
              'l\'estrazione". Nessun trucco e nessuna modifica al gioco: solo stati salvati e avanzamento a fotogrammi.',
    },
    'en': {
        'items': 'Items you deliver (in order)', 'clear': 'Clear', 'none_yet': 'none: add at least one',
        'target': 'What you want', 'slots': 'Min slots', 'skill': 'Skill', 'skill2': 'and skill', 'any': 'any',
        'none': 'none', 'points': 'points ≥', 'order': 'Order', 'soon': 'soonest', 'best': 'best',
        'count': '%d good cycles out of 5400 (one every %.1f s on average).', 'click': 'Click a result to start the timer on it.',
        'impossible': 'These items never give it: %s.', 'max_pts': '%s reaches %+d at most',
        'never': '%s never comes out', 'combo': 'they never come out together on one charm',
        'ancient': 'Ancient weapons only (from shards)', 'delay': 'Cycles between A and the draw',
        'live_ch': 'Channel 1 = %d  ·  cycle %d', 'saved_ch': 'Channel 1 in the save = %d',
        'now': 'If you press A on this cycle', 'next': 'Good results',
        'in': 'in %d cycles', 'in1': 'in 1 cycle', 'in_s': '(%.1f s)', 'now_hit': 'NOW', 'no_hit': 'No good result in a full loop (3 minutes): widen the target.',
        'need_live': 'This tool works live: channel 1 changes 30 times a second. Start Monster Hunter Tri in Dolphin; '
                     'below are the results from the saved value, i.e. right after loading.',
        'timer': 'Start timer', 'latency': 'your latency: %d ms', 'reset': 'reset',
        't_sync': 'Measuring Dolphin\'s clock…', 't_count': 'Press A in', 't_now': 'NOW!',
        't_target': 'Target: %s', 't_check': 'Checking when the draw happened…',
        't_ok': 'Got it! The draw happened on the right cycle.',
        't_err': 'You pressed %d %s %s (%+d ms). Latency corrected to %d ms: try again.',
        't_early': 'early', 't_late': 'late', 't_cyc1': 'cycle', 't_cycn': 'cycles',
        't_lost': 'No draw seen: were you on the result screen, and did you press A?',
        't_close': 'Close',
        'what': 'What to do',
        'h0': 'Without stopping the game: press "Start timer" and press A when the bar touches the line (the beeps '
              'help too). After each try the app measures how early or late you were and corrects itself.',
        'h1': 'Reach the quest result screen, on the equipment page, and make a save state (Shift+F1). Pause Dolphin.',
        'h2': 'Pick a result below and advance one frame at a time ("Frame Advance" hotkey) until "in N cycles" reaches 0 '
              'and the row says NOW. Then hold A and advance one more frame.',
        'h3': 'If you get something else, load the state (F1): what you got tells you how many cycles to correct '
              '"Cycles between A and the draw". No cheats and no game changes: only save states and frame advance.',
    },
}


def load_data():
    for p in (ui_kit.resource('charms.json'),
              os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'charms.json')):
        if os.path.exists(p):
            with open(p, encoding='utf-8') as f:
                return json.load(f)
    raise SystemExit('charms.json not found')


class CharmsApp(ui_kit.SaveApp):
    KEY = 'charms'
    TITLE = {'it': 'Amuleti di Tri', 'en': 'Tri Charms'}
    TEXT = TEXT
    SIZE = (920, 1000)

    def __init__(self):
        self.D = load_data()
        self._ctl = None
        self._tim = None
        self._res = None
        self.timer = None
        super().__init__()
        ttk.Style(self).configure('Card.TCheckbutton', background=self.C['surface'])
        ttk.Style(self).map('Card.TCheckbutton', background=[('active', self.C['surface'])])

    # the controls stay while the results below them are redrawn
    def clear_body(self):
        for w in self.body.winfo_children():
            if w is not self._ctl and w is not self._tim:
                w.destroy()
        self._res = None
        self.controls()

    def opts(self):
        s = self.settings
        skills = [(s.get('skill'), s.get('points', 1)), (s.get('skill2'), s.get('points2', 1))]
        return {'items': s.get('items', [442]), 'slots': s.get('slots', 0), 'skills': [x for x in skills if x[0]],
                'skill': s.get('skill'), 'points': s.get('points', 1), 'skill2': s.get('skill2'),
                'points2': s.get('points2', 1), 'ancient': s.get('ancient', True), 'order': s.get('order', 'soon'),
                'delay': s.get('delay', cc.DELAY), 'latency': s.get('latency', 0)}

    def target(self):
        o = self.opts()
        return {'slots': o['slots'], 'skills': o['skills'], 'ancient': o['ancient']}

    def set_opt(self, **kw):
        self.settings.update(kw)
        ui_kit.save_settings(self.KEY, self.settings)
        self._sig = None
        if self._ctl is not None:
            self._ctl.destroy()
            self._ctl = None
        self.refresh(force=True)
        if self.mem:
            self.show_live(self.from_live(self.mem))
        elif self._sig is None:
            self.controls()

    def controls(self):
        if self._ctl is not None and self._ctl.winfo_exists():
            return
        L, o = self.lang, self.opts()
        box = self._ctl = self.card(self.body)
        first = next((w for w in (self._tim, self._res) if w is not None and w.winfo_exists()), None)
        box.pack(fill='x', pady=(0, 12), side='top', **({'before': first} if first else {}))
        ttk.Label(box, text=self.t('items'), style='H2.TLabel').pack(anchor='w')
        row = ttk.Frame(box, style='Card.TFrame', borderwidth=0)
        row.pack(anchor='w', fill='x', pady=(6, 4))
        for it in cc.CHARMS + cc.SHARDS:
            ttk.Button(row, text='+ ' + cc.item_name(self.D, it, L),
                       command=lambda it=it: self.set_opt(items=self.opts()['items'] + [it])).pack(side='left', padx=(0, 6))
        chips = ttk.Frame(box, style='Card.TFrame', borderwidth=0)
        chips.pack(anchor='w', fill='x', pady=(0, 8))
        if o['items']:
            for n, it in enumerate(o['items'], 1):
                self.badge(chips, '%d. %s' % (n, cc.item_name(self.D, it, L)),
                           'accent' if it in cc.CHARMS else 'sea').pack(side='left', padx=(0, 6))
            ttk.Button(chips, text=self.t('clear'), command=lambda: self.set_opt(items=[])).pack(side='left', padx=6)
        else:
            ttk.Label(chips, text=self.t('none_yet'), style='CardMuted.TLabel').pack(side='left')

        ttk.Label(box, text=self.t('target'), style='H2.TLabel').pack(anchor='w', pady=(4, 0))
        tg = ttk.Frame(box, style='Card.TFrame', borderwidth=0)
        tg.pack(anchor='w', fill='x', pady=(6, 0))
        ttk.Label(tg, text=self.t('slots'), style='Card.TLabel').pack(side='left')
        sl = ttk.Combobox(tg, values=['0', '1', '2', '3'], width=3, state='readonly')
        sl.set(str(o['slots']))
        sl.bind('<<ComboboxSelected>>', lambda e: self.set_opt(slots=int(sl.get())))
        sl.pack(side='left', padx=(6, 16))
        ttk.Label(tg, text='   ' + self.t('order'), style='Card.TLabel').pack(side='left')
        orders = ['soon', 'best']
        od = ttk.Combobox(tg, values=[self.t(x) for x in orders], width=10, state='readonly')
        od.set(self.t(o['order']))
        od.bind('<<ComboboxSelected>>', lambda e: self.set_opt(order=orders[od.current()]))
        od.pack(side='left', padx=(6, 0))
        names = cc.skill_names(self.D, L)
        for sk_key, pt_key, label, empty in (('skill', 'points', 'skill', 'any'), ('skill2', 'points2', 'skill2', 'none')):
            r = ttk.Frame(box, style='Card.TFrame', borderwidth=0)
            r.pack(anchor='w', fill='x', pady=(6, 0))
            ttk.Label(r, text=self.t(label), style='Card.TLabel', width=10).pack(side='left')
            sk = ttk.Combobox(r, values=[self.t(empty)] + [x for _, x in names], width=24, state='readonly')
            sk.set(next((x for i, x in names if i == o[sk_key]), self.t(empty)))
            sk.bind('<<ComboboxSelected>>', lambda e, sk=sk, k=sk_key: self.set_opt(
                **{k: None if sk.current() == 0 else names[sk.current() - 1][0]}))
            sk.pack(side='left', padx=(6, 6))
            ttk.Label(r, text=self.t('points'), style='Card.TLabel').pack(side='left')
            pt = ttk.Combobox(r, values=[str(i) for i in range(1, 11)], width=3, state='readonly')
            pt.set(str(o[pt_key]))
            pt.bind('<<ComboboxSelected>>', lambda e, pt=pt, k=pt_key: self.set_opt(**{k: int(pt.get())}))
            pt.pack(side='left', padx=(6, 0))
        tg2 = ttk.Frame(box, style='Card.TFrame', borderwidth=0)
        tg2.pack(anchor='w', fill='x', pady=(8, 0))
        self._anc = tk.BooleanVar(self, value=o['ancient'])
        ttk.Checkbutton(tg2, text=self.t('ancient'), variable=self._anc, style='Card.TCheckbutton',
                        command=lambda: self.set_opt(ancient=self._anc.get())).pack(side='left')
        ttk.Label(tg2, text='   ' + self.t('delay'), style='Card.TLabel').pack(side='left')
        dl = ttk.Combobox(tg2, values=[str(i) for i in range(0, 13)], width=3, state='readonly')
        dl.set(str(o['delay']))
        dl.bind('<<ComboboxSelected>>', lambda e: self.set_opt(delay=int(dl.get())))
        dl.pack(side='left', padx=(6, 0))
        tr = ttk.Frame(box, style='Card.TFrame', borderwidth=0)
        tr.pack(anchor='w', fill='x', pady=(10, 0))
        ttk.Button(tr, text=self.t('timer'), command=lambda: self.start_timer()).pack(side='left')
        ttk.Label(tr, text='   ' + self.t('latency', o['latency']), style='CardMuted.TLabel').pack(side='left')
        ttk.Button(tr, text=self.t('reset'), command=lambda: self.set_opt(latency=0)).pack(side='left', padx=8)

    # ---- press timer
    def start_timer(self, want=None):
        o = self.opts()
        if not self.mem or not o['items']:
            return
        if self.timer:
            self.timer.stop = True
        self.timer = cc.PressTimer(dm_attach, self.D, o['items'], self.target(), o['delay'], o['latency'],
                                   want=want)
        self._beeps = set()
        if self._tim is not None:
            self._tim.destroy()
        C = self.C
        self._tim = self.card(self.body)
        self._tim.pack(fill='x', pady=(0, 12), side='top', after=self._ctl)
        self._tl = tk.Label(self._tim, text='', font=self.F['h1'], bg=C['surface'], fg=C['ink'], anchor='w')
        self._tl.pack(anchor='w', fill='x')
        self._tc = tk.Canvas(self._tim, height=34, bg=C['sunk'], highlightthickness=0)
        self._tc.pack(fill='x', pady=(6, 6))
        self._ts = tk.Label(self._tim, text='', bg=C['surface'], fg=C['muted'], anchor='w', justify='left',
                            wraplength=760)
        self._ts.pack(anchor='w', fill='x')
        self.after(10, self.tick_timer)

    def tick_timer(self):
        tm, C = self.timer, self.C
        if tm is None or self._tim is None or not self._tim.winfo_exists():
            return
        desc = lambda res: '  ·  '.join(cc.describe(self.D, x, self.lang) for x in res)
        cv = self._tc
        w = max(200, cv.winfo_width())
        line = int(w * 0.8)
        cv.delete('all')
        cv.create_line(line, 0, line, 34, fill=C['gold'], width=4)
        if tm.state == 'sync':
            self._tl.configure(text=self.t('t_sync'), fg=C['muted'])
        elif tm.state == 'count':
            r = tm.remaining()
            if r is not None:
                for b in (2, 1, 0):
                    if r <= b and b not in self._beeps:
                        self._beeps.add(b)
                        self.bell()
                x = line - r * (line / 2.0)
                cv.create_rectangle(max(0, x - 6), 4, max(0, x + 6), 30, fill=C['sea'], outline='')
                self._tl.configure(text=('%s %.3f s' % (self.t('t_count'), r)) if r > 0 else self.t('t_now'),
                                   fg=C['gold'] if r <= 0.5 else C['ink'])
                self._ts.configure(text=self.t('t_target', desc(tm.results)))
        elif tm.state == 'check':
            self._tl.configure(text=self.t('t_check'), fg=C['muted'])
        else:
            self.finish_timer()
            return
        self.after(10, self.tick_timer)

    def finish_timer(self):
        tm, C = self.timer, self.C
        self.timer = None
        if tm.state == 'done' and tm.error_cycles == 0:
            msg, fg = self.t('t_ok'), C['ok']
        elif tm.state == 'done':
            lat = int(round(self.opts()['latency'] + tm.error_ms * 0.7))
            n = abs(tm.error_cycles)
            msg = self.t('t_err', n, self.t('t_cyc1') if n == 1 else self.t('t_cycn'),
                         self.t('t_late') if tm.error_cycles > 0 else self.t('t_early'), tm.error_ms, lat)
            fg = C['bad']
            self.settings['latency'] = lat
            ui_kit.save_settings(self.KEY, self.settings)
        else:
            msg, fg = self.t('t_lost'), C['bad']
        self._tl.configure(text=msg, fg=fg, font=self.F['h2'], wraplength=760, justify='left')
        self._tc.pack_forget()
        ttk.Button(self._tim, text=self.t('t_close'), command=self.close_timer).pack(anchor='w', pady=(8, 0))

    def close_timer(self):
        if self._tim is not None:
            self._tim.destroy()
        self._tim = None
        self.set_opt()

    def from_save(self, block, ctx):
        return cc.from_block(block)

    def from_live(self, mem):
        return cc.from_live(mem)

    # ---- results: built once, then only their texts change (channel 1 changes 30 times a second)
    def _draw(self, model, ctx):
        sig = (ctx['mode'], self.lang, repr(model))
        if sig == self._sig:
            return
        self._sig = sig
        if self._res is None or not self._res.winfo_exists() or self._res_lang != self.lang:
            if self._res is not None and self._res_lang != self.lang and self._ctl is not None:
                self._ctl.destroy()              # language changed: the controls are rebuilt too
                self._ctl = None
            self.clear_body()
            self.build_results()
        self.controls()
        self.update_results(model)

    def render(self, parent, s, ctx):           # not used: _draw builds and updates in place
        self.build_results()
        self.update_results(s)

    def build_results(self):
        C = self.C
        self.controls()
        self._res_lang = self.lang
        f = self._res = ttk.Frame(self.body)
        f.pack(fill='x', side='top')
        self._r_need = ttk.Label(f, text=self.t('need_live'), style='Muted.TLabel', wraplength=720, justify='left')
        self._r_ch = ttk.Label(f, text='', style='Muted.TLabel')
        self._r_ch.pack(anchor='w', pady=(0, 8))
        now = self.card(f)
        now.pack(fill='x')
        ttk.Label(now, text=self.t('now'), style='CardMuted.TLabel').pack(anchor='w')
        self._r_now = tk.Label(now, text='', font=self.F['big'], bg=C['surface'], fg=C['ink'], wraplength=720,
                               justify='left', anchor='w')
        self._r_now.pack(anchor='w', fill='x', pady=(2, 0))
        lst = self.card(f)
        lst.pack(fill='x', pady=(12, 0))
        ttk.Label(lst, text=self.t('next'), style='H2.TLabel').grid(row=0, column=0, columnspan=2, sticky='w')
        self._r_info = ttk.Label(lst, text='', style='CardMuted.TLabel', wraplength=720, justify='left')
        self._r_info.grid(row=1, column=0, columnspan=2, sticky='w', pady=(0, 4))
        self._r_rows, self._r_res = [], [None] * 7
        for i in range(7):
            b = tk.Label(lst, text='', font=self.F['badge'], padx=8, pady=2, width=14)
            t = ttk.Label(lst, text='', style='Card.TLabel', wraplength=600, justify='left')
            b.grid(row=2 + i, column=0, sticky='nw', pady=1)
            t.grid(row=2 + i, column=1, sticky='w', padx=8, pady=1)
            for w in (b, t):                     # on press: start the timer for this row
                w.bind('<ButtonPress-1>', lambda e, i=i: self.click_row(i))
            self._r_rows.append((b, t))
        what = self.card(f)
        what.pack(fill='x', pady=(12, 0))
        ttk.Label(what, text=self.t('what'), style='H2.TLabel').pack(anchor='w', pady=(0, 4))
        for k in ('h0', 'h1', 'h2', 'h3'):
            ttk.Label(what, text='•  ' + self.t(k), style='Card.TLabel', wraplength=720, justify='left').pack(
                anchor='w', pady=1)

    def click_row(self, i):
        if self.mem and self._r_res[i]:
            self.start_timer(want=cc.key(self._r_res[i]))

    def update_results(self, s):
        C, L, o = self.C, self.lang, self.opts()
        if s.get('saved'):
            self._r_need.pack(anchor='w', pady=(0, 6), before=self._r_ch)
            self._r_ch.configure(text=self.t('saved_ch', s['ch1']))
        else:
            self._r_need.pack_forget()
            self._r_ch.configure(text=self.t('live_ch', s['ch1'], s['frame']))
        if not o['items']:
            self._r_now.configure(text='—', fg=C['muted'])
            self._r_info.configure(text='')
            for i, (b, t) in enumerate(self._r_rows):
                b.grid_remove()
                t.grid_remove()
            return
        tg = self.target()
        p = cc.plan(self.D, s['ch1'], o['items'], tg, o['delay'], limit=7, order=o['order'])
        desc = lambda res: '  ·  '.join(cc.describe(self.D, x, L) for x in res)
        self._r_now.configure(text=desc(p['now']), fg=C['gold'] if cc.hit(p['now'], tg) else C['ink'])
        if p['count']:
            info = self.t('count', p['count'], 180.0 / p['count']) + ('  ' + self.t('click') if self.mem else '')
        else:
            names = dict(cc.skill_names(self.D, L))
            need = dict(tg['skills'])
            why = [self.t('max_pts', names[i], bp) if bp is not None else self.t('never', names[i])
                   for i, bp in p['best_points'].items() if bp is None or bp < need[i]]
            if not why and need:
                why = [self.t('combo')]
            info = self.t('impossible', '; '.join(why)) if why else self.t('no_hit')
        self._r_info.configure(text=info)
        kinds = {'gold': (C['gold'], C['gold_soft']), 'accent': (C['accent'], C['accent_soft']),
                 'muted': (C['muted'], C['sunk'])}
        for i, (b, t) in enumerate(self._r_rows):
            if i >= len(p['hits']):
                self._r_res[i] = None
                b.grid_remove()
                t.grid_remove()
                continue
            k, res = p['hits'][i]
            self._r_res[i] = res
            kind = 'gold' if k == 0 else 'accent' if k <= 90 else 'muted'
            fg, bg = kinds[kind]
            b.configure(text=self.t('now_hit') if k == 0 else self.t('in1') if k == 1 else self.t('in', k),
                        fg=fg, bg=bg, cursor='hand2' if self.mem else '')
            when = '' if k == 0 else (self.t('in_s', k / 30.0) if k < 1800 else '(%d:%02d)' % divmod(round(k / 30), 60))
            t.configure(text='%s  %s' % (when, desc(res)), cursor='hand2' if self.mem else '')
            b.grid()
            t.grid()


if __name__ == '__main__':
    CharmsApp().mainloop()
