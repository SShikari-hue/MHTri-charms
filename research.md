# How it works: charms and shards in Monster Hunter Tri (PAL RMHP08)

Source: the decomp [InusualZ/mhtri-decomp](https://github.com/InusualZ/mhtri-decomp) (USA), with the key points
verified on the PAL `main.dol`, plus measurements of Dolphin's RAM.

## The draw

- Mystery, Shining and Timeworn Charms (items 440-442) and Rustshards / Ancient Shards (110, 111) are turned
  into equipment (`equip_from_item_id`) on the quest result screen, on the equipment page, about 4 game cycles
  after you press A.
- They use channel 1 of `ran_suu`: `s = (max(s,1) * 176) % 65363`. Channel 1 is at `0x8065AA7A` (PAL), next to
  the game-loop counter at `0x8065AA6C`. All four channels start at 16 and stay on the same loop of
  **5400 values**.
- Charm: one draw picks a row of the charm's table (weighted). The row fixes the talisman type and the skill
  points; further draws pick the slots (1-3) and which skills of the row's skill groups you get.
- Shard: one draw picks a weapon from a weighted table; about 10% are ancient (rusted / worn) weapons.
- Several items delivered together use consecutive draws: the whole batch depends on one starting value.

## Measurements in Dolphin

Reading channel 1 and the loop counter about 500 times a second while the game ran:

| What | Result |
|---|---|
| game loop | 30 cycles per second |
| channel 1 per cycle | exactly 1 step (598 of 600 samples; the other 2 were reads straddling a cycle) |
| full loop of channel 1 | 5400 cycles = 3 minutes |
| during full-screen videos | the loop and channel 1 stop |

So, as long as nothing else draws from channel 1 on the result screen, the value 4 cycles after pressing A,
and therefore the result, is fixed by the exact cycle you press A on.

## Simulations over the whole loop

Each of the 5400 starting values, in the order the game goes through them (one per cycle):

| Item | Distinct results | Notes |
|---|---|---|
| Mystery Charm | 2118 | 1 slot at most (179 cycles out of 5400) |
| Shining Charm | 2690 | 2 slots on 102 cycles |
| Timeworn Charm | 3873 | 3 slots on 24 cycles (0.4%), one every 6.7 s on average |
| Rustshard / Ancient Shard | 10 weapons | ancient weapon on 541 cycles (10%), one every 0.3 s on average |

- The same charm never lasts more than 2 cycles in a row, and a 3-slot Timeworn Charm lasts exactly 1 cycle
  (33 ms); an ancient weapon lasts at most 3 cycles.
- Only **26-32%** of the charms allowed by the tables can come out at all (Timeworn: 3873 of 14631), because
  the generator only has 5400 states. Example: with a Timeworn Charm, Evade Dist never goes above +4.

## Manipulating it without cheats or code changes

*(v0.1.0 method, kept for the record: it assumed nothing else draws from channel 1, which is wrong; see the
next section for what replaced it.)*

What works with Dolphin's own features only (no cheat codes, no memory writes, no patched game):

1. Reach the result screen, on the equipment page, make a **save state** and **pause**.
2. Read channel 1 (the app does it live) and pick a result: the app says how many cycles away it is.
3. **Frame advance** until it says NOW, then hold A and advance one more frame.
4. If the result differs, load the state: the cycle where what you got appears tells you how much to correct
   the delay (default 4), once and for all.

Without frame advance, a timer makes it feasible in Dolphin at normal speed. Dolphin's game loop is very
regular: over 45 s of continuous running, 33.37 ms per cycle with a 1.85 ms standard deviation, and predicting
the start of a cycle up to 30 s ahead from the last 10 s gave a 2.7 ms standard deviation (one isolated 42 ms
hiccup). So the moment to press A (the middle of the target cycle) is known to a few milliseconds, well inside
the 33 ms window; what is left is the player's own timing and the input latency. The app counts down to that
moment and, after the press, finds the draw in RAM (channel 1 jumps by more than one step in a cycle) to tell
how early or late the press was, and corrects the latency. In a simulated game, presses within ±12 ms of the
timer hit the target cycle and presses 45 ms off were detected as one cycle early or late.

On a real console the generator can't be seen at all, so none of this applies there.

## Why v0.1.0 got it wrong, and what replaced it

Testers reported wrong predictions. Two causes, both found in the decomp and checked in Dolphin:

- **The villagers draw from channel 1 too.** The game loop draws channel 1 once per cycle (`mh3_pad`, next to
  the cycle counter `system_w+0x0C`), but the town and villager AI (`lb_npc`, `ai_npc`, ~100 call sites) also
  call `ran_suu(1)`, and the result screen keeps them running. Measured in Loc Lac: 7 cycles out of 449
  advanced by 2. So a target a few seconds ahead drifts by several steps, and a one-cycle window can be skipped
  altogether. The old timer predicted up to 30 s ahead from the generator alone, and its draw detection
  ("channel 1 jumped by more than one step") was fooled by the villagers.
- **The press was counted one cycle early.** The result screen (`menu_result.cpp`) starts the appraisal when it
  sees A (`select_mode` 0 -> 1) and fills the equipment grid when `equip_wait > 3`, i.e. 4 cycles after the cycle
  that read A. But the pad is read at the start of a cycle, so A pressed during cycle F is seen on F + 1:
  the draws are on F + 5, not F + 4.

What replaced it: Dolphin replays a save state exactly, villagers included (two loads of the same state: 746
of 746 cycles identical). The app samples channel 1 every millisecond and keeps, per timeline, the value at the
end of each cycle. After the state is loaded again, the cycle counter is back on a recorded timeline and the
draw value for every future cycle is known: it is the recorded value of the draw cycle, when that cycle
advanced by exactly one step (otherwise a villager drew in it and the order is unknown: those cycles are
skipped). The app also reads player 1's buttons (`Psw[0]+0x2C0`, A = 0x10) to see on which cycle the game
took A, and the delivered pieces from the quest result work (`get_qResult_work()+0x304`: one (id, count) pair
per item id, appraised pair by pair, so [440, 441, 440] is appraised as [440, 440, 441]).

The equipment page's countdown is `120 * frame_scale` = 3600 cycles (2 minutes); when it runs out the grid is
filled at once, so that is the longest useful recording.

Addresses (PAL / NTSC-U): system_w 0x8065AA60 / 0x806585E0 (channel 1 at +0x1A, counter at +0x0C), Psw
0x8065B7D0 / 0x80659350, q_result_work 0x8066C668 / 0x8066A1E8. NTSC-U ones come from the decomp (RMHE08) and
match its main.dol; PAL ones from the same code in the PAL main.dol (`tools/xref.py`, `tools/scan.py`).
`tools/sim_test.py` checks the whole chain (recording, reload, timer, press detection) on a simulated game.

## Verified on the real result screen (2026-12-17)

PAL game, a player's save state taken during an offline quest, delivered pieces read from RAM as Mystery
Charm, Rustshard x2, Shining Charm (appraised in that order). After recording and reloading a save state taken
on the equipment page before A:

- A pressed during cycle T is seen by the game on T + 1 (`Psw` held bit), and the equipment records are written
  on T + 5: the 4-cycle delay of the decomp, after the one-cycle input delay.
- The four `_EQUIP` records the game wrote (found in MEM2) matched the app's prediction field by field (talisman
  type, slots, skill ids and points, weapon kind and id) in 5 of 5 tries: 3 frame-exact presses on different
  targets and 2 with the press timer (error 0 cycles; one of them gave the aimed-for Anti-Theft +7 charm and a
  Rusted Great Sword).

A save state made from a Riivolution-patched game (e.g. an online-server patch) only replays with the same
patch loaded: started from the plain disc the game hangs at the end of the quest.

## Not verified yet

- Windows and macOS live reading follow the same approach as Dolphin Memory Engine but haven't been tested.
- NTSC-U: addresses checked against its main.dol, not run.
