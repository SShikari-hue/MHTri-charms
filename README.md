# MHTri charms

An app for Monster Hunter Tri (Wii, Dolphin) that shows **what the charms and shards you deliver will turn
into**, cycle by cycle, and **how many cycles to wait** for the charm or ancient weapon you want. It reads the
game's random number generator **live** from Dolphin's memory.

> **Status:** the prediction model comes from the game code and matches it on every value, and the generator
> was measured live in Dolphin, but no charm has been checked against the result screen yet. Treat it as a
> beta: the first try tells you whether the delay needs calibrating (see below).

![screenshot](app/docs/screenshot.png)

## Usage

1. Download the file for your system from the [*Releases*](../../releases) page and run it (nothing to install).
2. Add the items you are delivering, in order: Mystery, Shining or Timeworn Charm, Rustshard, Ancient Shard.
3. Set what you want: minimum slots, a skill with minimum points, or (for shards) ancient weapons only.
4. With the game running in Dolphin the app shows what you get if you press A on the current cycle and the
   next good results, with how many cycles (1/30 s each) away they are.

## How to get the result you want (no cheats)

**With the timer (game keeps running).** On the quest result screen, on the equipment page, press
**Start timer**. The app picks the next good result at least 3 seconds away and counts down to the exact moment
to press A, with a bar sliding towards a line and beeps at -2, -1 and 0 s. Press A when the bar touches the
line. Right after, it reads from Dolphin's memory on which cycle the draw happened and tells you if you were
early or late, and by how many milliseconds; your latency is corrected automatically for the next try.
The window is one cycle (33 ms): with practice and a save state to retry, it's within reach.

**With frame advance (exact).**

1. On the quest result screen, on the equipment page, make a Dolphin save state (Shift+F1) and pause.
2. Advance one frame at a time (Dolphin's "Frame Advance" hotkey) until the result you want says **NOW**.
3. Hold A and advance one more frame.
4. If you get something else, load the state (F1): find what you got in the list and adjust *Cycles between A
   and the draw* by the difference. This only needs doing once.

Only Dolphin's save states and frame advance are used: no cheat codes, no memory writes, no game changes.
Why this works, and why it can't realistically be done by hand: [research.md](research.md).

## Live reading

| System | How it reads memory | Permissions |
|---|---|---|
| Linux (Flatpak too) | Dolphin's shared memory file, through `/proc/<pid>/fd` | none |
| Windows | `ReadProcessMemory` on the Dolphin process | none |
| macOS | `task_for_pid` | must be started with `sudo` from Terminal |

When the game isn't running, the app shows the results from the value stored in your save, i.e. right after
loading it. Versions: European RMHP08 (measured), American RMHE08 (addresses derived, not verified).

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
    python charms_portable.py --items 442 --skill attack --points 5  a skill with at least +5
    python charms_portable.py --items 110 --watch                    Rustshard: next ancient weapons

    python charms_portable.py --items 442 --slots 3 --timer          countdown to the moment to press A

`--help` lists the other options (`--latency`, `--delay`, `--count`, `--any-weapon`, `--seed`, `--save`...).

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
