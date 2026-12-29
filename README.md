# MHTri charms

An app for Monster Hunter Tri (Wii, Dolphin) that shows **what the charms and shards you deliver will turn
into**, cycle by cycle, and **how many cycles to wait** for the charm or ancient weapon you want. It reads the
game's random number generator **live** from Dolphin's memory.

> **Status (v0.2.0):** v0.1.0 gave wrong predictions: it assumed the generator advances exactly one step per
> cycle, but the villagers draw from it too, at irregular times (and the press was counted one cycle early).
> v0.2.0 records what really happens and uses Dolphin save states, which replay exactly, villagers included.
> **Verified on the real result screen** (PAL, Mystery + Shining Charm + 2 Rustshards): with a frame-exact
> press and with the timer, the game produced exactly the predicted charms and weapons (5 of 5 tries).

![screenshot](app/docs/screenshot.png)

## Usage

1. Download the file for your system from the [*Releases*](../../releases) page and run it (nothing to install).
2. On the quest result screen the app reads the charms and shards you are delivering from the game. Elsewhere
   you can add them by hand (Mystery, Shining or Timeworn Charm, Rustshard, Ancient Shard).
3. Set what you want: minimum slots and up to two skills with their minimum points (both on the same charm),
   or, for shards, ancient weapons only.
4. With the game running in Dolphin the app shows what you get if you press A on the current cycle and the
   good results, with how many cycles (1/30 s each) away they are. Until you reload a save state (see below)
   this is only an **estimate**; after it, it is **exact**. *Order: soonest* lists them in time order; *best*
   puts the strongest first (more points in the wanted skills, then more slots).
5. It also says how often the target comes up, and when a target can't come out at all (the generator only
   reaches about 30% of the charms in the game's tables) it shows the highest points actually reachable.

## How to get the result you want (no cheats)

The villagers use the same random generator as the charms, at irregular times, so what A gives a few seconds
from now can't be computed from the generator alone. But a Dolphin save state replays exactly, villagers
included, so the app records the game and then knows the future:

1. On the quest result screen, on the equipment page, **before pressing A**, make a save state (Shift+F1).
2. Let the game run without pressing anything. The app records every cycle; the longer you wait, the further
   ahead it sees (the screen's own countdown gives up to 2 minutes).
3. Load the state (F1). The app says *State loaded: exact results for the next N cycles* and the list shows the
   good results with the exact cycle to press A on.
4. Then either:
   - **Timer:** click a result (or *Start timer* for the next one at least 3 s away) and press A when the bar
     touches the line (beeps at -2, -1 and 0 s). The app reads on which cycle the game saw A and tells you if
     you were early or late; your latency is corrected for the next try. The window is one cycle (33 ms).
   - **Frame advance (exact):** pause, advance one frame at a time until the result says **NOW**, then hold A
     and advance one more frame.
5. After the draw the app shows what was drawn and how many cycles after A it happened; if that differs from
   *Cycles between A and the draw* it corrects the setting by itself. Missed? Load the state and try again.

Only Dolphin's save states and frame advance are used: no cheat codes, no memory writes, no game changes.
Why this works, and why it can't realistically be done by hand: [research.md](research.md).

## Help test it

If you try it, please open an [issue](../../issues) with:

- the app version and your system (Windows / Linux, x86-64 / ARM64), and the game version (RMHP08 / RMHE08);
- whether you reloaded a save state (the app said *exact results*) and what the app showed for the cycle you
  pressed on, or the result you aimed at with the timer;
- what you actually got, and the *Last draw* / *A pressed on cycle* line the app showed after it.

## Live reading

| System | How it reads memory | Permissions |
|---|---|---|
| Linux (Flatpak too) | Dolphin's shared memory file, through `/proc/<pid>/fd` | none |
| Windows | `ReadProcessMemory` on the Dolphin process | none |
| macOS | `task_for_pid` | must be started with `sudo` from Terminal |

With several Dolphins open, the app uses the one where the game is moving, not one that is paused or frozen.
When the game isn't running, the app shows the results from the value stored in your save, i.e. right after
loading it. Versions: European RMHP08 (measured in Dolphin), American RMHE08 (addresses checked against its
executable). The Japanese version is a different build and isn't supported.

## Downloads

| | x86-64 | ARM64 |
|---|---|---|
| Windows 10/11 | `MHTri-charms-windows-x64.exe` | `MHTri-charms-windows-arm64.exe` |
| Linux (glibc 2.35+) | `MHTri-charms-linux-x64.AppImage` | `MHTri-charms-linux-arm64.AppImage` |

There is no ready-made macOS build; you can run it from source (see below).
The executables are not signed. On Windows, the first time: *More info* → *Run anyway*.
On Linux: `chmod +x MHTri-charms-linux-*.AppImage`, then double-click it (works with Flatpak Dolphin too).

## Command line

`charms_portable.py` is the same tool without a window: one file, only Python 3 needed, same results as the app.

    python charms_portable.py --items 442,442 --slots 2 --watch     two Timeworn Charms, 2+ slots, live
    python charms_portable.py --items 442 --skill attack --points 5 --order best   strongest first
    python charms_portable.py --items 110 --watch                    Rustshard: next ancient weapons

    python charms_portable.py --slots 3 --timer          records, waits for the state reload, then counts down
    python charms_portable.py --skill attack --order best --timer --pick 2   timer on result 2

`--help` lists the other options (`--skill2`, `--points2`, `--latency`, `--delay`, `--count`, `--any-weapon`, `--seed`, `--save`...).

## From source

You need Python 3.8+ with tkinter (on Linux the `python3-tk` package):

    cd app
    python charms_app.py

To build the executable for the system you're on: `python -m pip install pyinstaller`, then `python build.py`
(on Linux it downloads `appimagetool` and creates the AppImage). The workflow `.github/workflows/build-app.yml`
builds all four executables (Actions → *Run workflow*, or a `v*` tag, which attaches them to the release).
After changing the app modules, `python make_portable.py` regenerates `charms_portable.py`.

The app stores its settings (items, target, delay, language) in `mhtri-tools/charms.json`, in the user's
configuration folder.

Unofficial project, not affiliated with Capcom. Monster Hunter is a trademark of Capcom.
