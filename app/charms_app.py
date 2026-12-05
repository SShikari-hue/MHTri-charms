#!/usr/bin/env python3
"""MHTri charms: what the charms and shards you deliver will turn into, cycle by cycle, read live from Dolphin,
and how many cycles to wait for the result you want. The calculation is in charms_core.py, shared with the
command-line version.
"""
import json, os, tkinter as tk
from tkinter import ttk

import charms_core as cc
import ui_kit

TEXT = {
    'it': {
        'items': 'Oggetti da consegnare (in ordine)', 'clear': 'Svuota', 'none_yet': 'nessuno: aggiungine almeno uno',
        'target': 'Cosa cerchi', 'slots': 'Slot minimi', 'skill': 'Abilità', 'any': 'qualsiasi', 'points': 'punti ≥',
        'ancient': 'Solo armi antiche (dai frammenti)', 'delay': 'Cicli fra A e l\'estrazione',
        'live_ch': 'Canale 1 = %d  ·  ciclo %d', 'saved_ch': 'Canale 1 nel salvataggio = %d',
        'now': 'Se premi A in questo ciclo', 'next': 'Prossimi risultati buoni',
        'in': 'fra %d cicli', 'in1': 'fra 1 ciclo', 'in_s': '(%.1f s)', 'now_hit': 'ADESSO', 'no_hit': 'Nessun risultato buono in un giro intero (3 minuti): allarga l\'obiettivo.',
        'need_live': 'Questo strumento serve dal vivo: il canale 1 cambia 30 volte al secondo. Avvia Monster Hunter Tri '
                     'in Dolphin; qui sotto vedi i risultati a partire dal valore salvato, cioè subito dopo il caricamento.',
        'what': 'Cosa fare',
        'h1': 'Arriva alla schermata dei risultati della quest, sulla pagina dell\'equipaggiamento, e fai uno stato salvato '
              '(Maiusc+F1). Metti in pausa Dolphin.',
        'h2': 'Scegli un risultato qui sotto e avanza di un fotogramma alla volta (tasto "Frame Advance") finché "fra N cicli" '
              'arriva a 0 e la riga diventa ADESSO. Poi tieni premuto A e avanza ancora di un fotogramma.',
        'h3': 'Se esce altro, ricarica lo stato (F1): il risultato ottenuto dice di quanti cicli correggere "Cicli fra A e '
              'l\'estrazione". Nessun trucco e nessuna modifica al gioco: solo stati salvati e avanzamento a fotogrammi.',
    },
    'en': {
        'items': 'Items you deliver (in order)', 'clear': 'Clear', 'none_yet': 'none: add at least one',
        'target': 'What you want', 'slots': 'Min slots', 'skill': 'Skill', 'any': 'any', 'points': 'points ≥',
        'ancient': 'Ancient weapons only (from shards)', 'delay': 'Cycles between A and the draw',
        'live_ch': 'Channel 1 = %d  ·  cycle %d', 'saved_ch': 'Channel 1 in the save = %d',
        'now': 'If you press A on this cycle', 'next': 'Next good results',
        'in': 'in %d cycles', 'in1': 'in 1 cycle', 'in_s': '(%.1f s)', 'now_hit': 'NOW', 'no_hit': 'No good result in a full loop (3 minutes): widen the target.',
        'need_live': 'This tool works live: channel 1 changes 30 times a second. Start Monster Hunter Tri in Dolphin; '
                     'below are the results from the saved value, i.e. right after loading.',
        'what': 'What to do',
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
        super().__init__()
        ttk.Style(self).configure('Card.TCheckbutton', background=self.C['surface'])
        ttk.Style(self).map('Card.TCheckbutton', background=[('active', self.C['surface'])])

    # the controls stay while the results below them are redrawn
    def clear_body(self):
        for w in self.body.winfo_children():
            if w is not self._ctl:
                w.destroy()
        self.controls()

    def opts(self):
        s = self.settings
        return {'items': s.get('items', [442]), 'slots': s.get('slots', 0), 'skill': s.get('skill'),
                'points': s.get('points', 1), 'ancient': s.get('ancient', True), 'delay': s.get('delay', cc.DELAY)}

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
        box.pack(fill='x', pady=(0, 12), side='top')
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
        names = cc.skill_names(self.D, L)
        ttk.Label(tg, text=self.t('skill'), style='Card.TLabel').pack(side='left')
        sk = ttk.Combobox(tg, values=[self.t('any')] + [n for _, n in names], width=22, state='readonly')
        sk.set(next((n for i, n in names if i == o['skill']), self.t('any')))
        sk.bind('<<ComboboxSelected>>', lambda e: self.set_opt(
            skill=None if sk.current() == 0 else names[sk.current() - 1][0]))
        sk.pack(side='left', padx=(6, 6))
        ttk.Label(tg, text=self.t('points'), style='Card.TLabel').pack(side='left')
        pt = ttk.Combobox(tg, values=[str(i) for i in range(1, 11)], width=3, state='readonly')
        pt.set(str(o['points']))
        pt.bind('<<ComboboxSelected>>', lambda e: self.set_opt(points=int(pt.get())))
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

    def from_save(self, block, ctx):
        return cc.from_block(block)

    def from_live(self, mem):
        return cc.from_live(mem)

    def render(self, parent, s, ctx):
        C, L, o = self.C, self.lang, self.opts()
        self.controls()
        if s.get('saved'):
            ttk.Label(parent, text=self.t('need_live'), style='Muted.TLabel', wraplength=720, justify='left').pack(
                anchor='w', pady=(0, 6))
            ttk.Label(parent, text=self.t('saved_ch', s['ch1']), style='Muted.TLabel').pack(anchor='w', pady=(0, 8))
        else:
            ttk.Label(parent, text=self.t('live_ch', s['ch1'], s['frame']), style='Muted.TLabel').pack(
                anchor='w', pady=(0, 8))
        if not o['items']:
            return
        p = cc.plan(self.D, s['ch1'], o['items'], o, o['delay'], limit=7)
        desc = lambda res: '  ·  '.join(cc.describe(self.D, x, L) for x in res)

        now = self.card(parent)
        now.pack(fill='x')
        ttk.Label(now, text=self.t('now'), style='CardMuted.TLabel').pack(anchor='w')
        good = cc.hit(p['now'], o)
        tk.Label(now, text=desc(p['now']), font=self.F['big'], bg=C['surface'], fg=C['gold'] if good else C['ink'],
                 wraplength=720, justify='left', anchor='w').pack(anchor='w', fill='x', pady=(2, 0))

        lst = self.card(parent)
        lst.pack(fill='x', pady=(12, 0))
        ttk.Label(lst, text=self.t('next'), style='H2.TLabel').pack(anchor='w', pady=(0, 4))
        if not p['hits']:
            ttk.Label(lst, text=self.t('no_hit'), style='CardMuted.TLabel').pack(anchor='w')
        for k, res in p['hits']:
            row = ttk.Frame(lst, style='Card.TFrame', borderwidth=0)
            row.pack(anchor='w', fill='x', pady=1)
            if k == 0:
                lab = self.badge(row, self.t('now_hit'), 'gold')
            else:
                lab = self.badge(row, self.t('in1') if k == 1 else self.t('in', k), 'accent' if k <= 30 else 'muted')
            lab.configure(width=14)
            lab.pack(side='left', anchor='n')
            ttk.Label(row, text='%s  %s' % ('' if k == 0 else self.t('in_s', k / 30.0), desc(res)),
                      style='Card.TLabel', wraplength=600, justify='left').pack(side='left', padx=8)

        what = self.card(parent)
        what.pack(fill='x', pady=(12, 0))
        ttk.Label(what, text=self.t('what'), style='H2.TLabel').pack(anchor='w', pady=(0, 4))
        for k in ('h1', 'h2', 'h3'):
            ttk.Label(what, text='•  ' + self.t(k), style='Card.TLabel', wraplength=720, justify='left').pack(
                anchor='w', pady=1)


if __name__ == '__main__':
    CharmsApp().mainloop()
