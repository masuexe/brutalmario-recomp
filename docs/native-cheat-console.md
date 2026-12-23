# Built-in practice cheat console

## Problem

The earlier practice console is a Python tool. It writes `cheats.force` and
`cheats.script`, and the runtime reads those files every frame. That workflow
needs a terminal, a live process and external files. The product must carry the
same practice controls in the game window.

## Built-in console

The runtime patch `0010-builtin-cheat-console.patch` adds an in-game console.

- Press the backquote key (`~`) to open the console. The guest freezes.
- Press Escape or backquote to close the console without a command.
- Press Enter to run a command.
- `SNESRECOMP_CHEAT_CONSOLE=1` opens the console at startup.
- `SNESRECOMP_CHEAT_CONSOLE_COMMANDS` runs a semicolon-separated command batch
  for an automated check.

The console draws a 512x448 panel. It lists the commands and shows the current
input and status.

## Commands

| Command | Effect |
| --- | --- |
| `invincible` | Toggle the held star timer |
| `swim` | Toggle air swim |
| `lives N` | Set the life counter |
| `music HEX` | Request a music slot |
| `music off` | Clear the requested slot |
| `map M X Y` | Queue a map teleport |
| `teleport ROOM` | Queue a room transfer |
| `complete` | Queue completion flags and a map reload |
| `help` | Show the command list |
| `close` | Close the console |

Map and room transfers use the same internal guest-script sequence as the old
Python console. They do not write a file.

## Active verification (2026-12-23)

Rebuild r52 after applying runtime patch 0020. The console used the map
reload's position to decide whether the queue needed starting. With three
writes already queued ahead of the reload, the idle scheduler skipped
the first write. The console now tracks the start of the whole batch.
`complete` queues 96 level flags at `$1EA2`, 15 event bytes at `$1F02`,
four switches at `$1F27` and the map 6 reload. The
[launcher presets](completion-cheat-product.md) also set the exit count,
Dragon Coin flags and midway records. The console leaves those fields alone.

Run `PYTHONPATH=tests python3 -B -m unittest -v test_cheat_console` or
`python3 tests/active_suite.py` with a prepared build.

- The compiled host test drives the parser and scheduler with a fresh
  queue, a drained queue and an unfinished map transfer. It checks the
  full 128 KiB of WRAM against a seeded buffer without running guest code.
  On the previous host, both idle cases left `$1EA2` at the seed value.
- Six headless Linux boots compare a control with five command batches
  at frames 0, 1, 2 and 60. They check the life counter, music requests,
  the invincibility timer, missing arguments, closing and guest resumption.
  Each session records the input, configuration, ROM and executable hashes.
  Boot initialization clears the one-time writes. These checks do not
  establish audible output, save persistence or a course clear.

## Historical r14 verification

The startup overlay dump showed a 512×448 panel. The desktop console
requires a keyboard for text entry.

## Status (2026-11-02)

The earlier Windows roughly 3 FPS defect is repaired. Launch-setting environment
queries were on the ROM bus path; they now run once per content load. The
console code itself is unchanged. Fresh Linux and Windows checks qualify the
performance repair and console open/close lifecycle; see
[the performance report](windows-console-performance.md) for exact identities,
regressions, bundle paths and remaining limits.

The report records the `product-r14-console-fixed-*20261102.zip` bundles.
The older `product-r14-cheat-console-experimental-win.zip` remains a preserved
slow historical build. These packages do not include the separate overworld
music ROM fix. Full command and desktop/audio acceptance remain distinct from
the headless regression results.

## User acceptance (2026-11-02)

The user reported no issues after testing the repaired console packages and
accepted this checkpoint. This supersedes the pending console playtest status
for those delivered binaries. It does not assert separate acceptance of every
command, audible output, or a complete game playthrough. The new
[product tool](product-tool.md) reuses these binaries as its first verified inputs.

## Teleport correction (2026-11-02)

A later user test found `teleport 0x00f` could enter 10F. The console incorrectly
wrote the room high flag to the adjacent low-byte exit record instead of the
separate high-byte table. Both platforms now use the corrected queue writes.
[The transfer report](native-console-teleport.md) lists the corrected
`product-r14-teleport-fix-*-v1.zip` bundles. Earlier console packages
remain historical artifacts with this defect. Linux and Windows fresh captures
confirm 00F and 10F remain distinct, with no startup performance regression.

## Swim correction (2026-11-02)

The second `swim` command now removes only the temporary air-swim override.
The game recalculates player water state from the genuine level and tile
conditions: dry land returns to normal, while real water retains swimming.
See [the swim report](native-console-swim.md) for interpreter checks, package
identities and Windows delivery to `D:/tmp/product-r14-swim-fix-windows-v1`.
These bundles include the prior teleport repair.

## Coordinate teleport (2026-11-02)

`xy X Y` (alias `tp X Y`) moves to world-pixel coordinates in the current room,
using decimal or explicit `0x` hexadecimal values. It requires normal in-level
play and rejects maps, loading, pipe/death/goal actions and locks. It resets
movement speed and fractions while preserving the room and real water flags.
See [coordinate command details](native-console-xy.md) for gates, tests and
fresh bundles. The user accepted the previous swim fix before this addition.
