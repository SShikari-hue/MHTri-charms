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

## Not verified yet

- The delay between pressing A and the draw (4 cycles from the decomp) has not been checked on the result
  screen, and neither has the absence of other draws from channel 1 there. The delay setting exists for this:
  one real try is enough to calibrate it.
- The order in which several delivered items are processed is assumed to be the order you enter them.
- North American version (RMHE08): addresses derived from the European ones.
- Windows and macOS live reading follow the same approach as Dolphin Memory Engine but haven't been tested.
