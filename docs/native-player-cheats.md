# Runtime practice cheats for the native product

## Start a practice session

`tools/play_native_cheats.py` starts the product build with practice cheats.
Choose a room or map position and optionally hold invincibility or air swim.
The [Windows practice launcher](windows-practice-cheats.md) uses the same
script generator in `tools/practice_script.py` for the active product.

```sh
python3 tools/play_native_cheats.py --menu
python3 tools/play_native_cheats.py --room 0x151
python3 tools/play_native_cheats.py --map 6 --x 0x128 --y 0x1e8
python3 tools/play_native_cheats.py --room 0x190 --invincible --air-swim
python3 tools/play_native_cheats.py --complete-all --lives 50
```

The launcher verifies the ROM, binary and packs before starting the game.
See [session and backup paths](native-launch-play.md) for save handling.
For the backquote menu in the game window, see the [built-in console](native-cheat-console.md).

## Options

| Option | Effect |
| --- | --- |
| `--room ROOM` | Enter any room id from `0x000` to `0x1FF` |
| `--fast` | Poll game state for room entry (the default) |
| `--legacy-entry` | Use fixed waits for room entry |
| `--existing-save` | Assume an overworld save when emitting a script for another session |
| `--map M --x X --y Y` | Transfer to map 0–255 at X and Y in 0–511 |
| `--invincible` | Hold star invincibility |
| `--air-swim` | Treat every level as water |
| `--lives N` | Set the life counter |
| `--stars N` | Set the bonus star count once |
| `--complete-all` | Open every saved level slot, event and switch |
| `--menu` | Ask for the destination and the toggles |
| `--emit PATH` | Write the host script and stop |

## Written fields

The tool builds a host script. The script writes these fields.

| WRAM | Value | Purpose |
| --- | --- | --- |
| `$19B8` | room low byte | Room transfer |
| `$19D8` | 4 plus room high byte | Room transfer page |
| `$1F11` | map id twice | Map transfer |
| `$1F17` | X, Y as two words, twice | Map transfer position |
| `$1F1F` | X>>4, Y>>4 as two words, twice | Map transfer tile |
| `$0100` | `0b` | Map loader mode |
| `$85` | `01` each frame | Water physics |
| `$1490` | `40` each frame | Star timer |
| `$0DBE` | life count | Life counter |
| `$0F48` | star count | One-time bonus star write |

Room transfer enters the lower-left node on map 6 and sets the destination
and transfer state. Only fixed-wait entry also sets the player position at
`$94`. With `--room 0x0FF --complete-all`, the script writes the completion flags
after entering the node and before loading the destination. Setting them on
the overworld can prevent the Y press from entering the node.

## Historical headless checks

The paths below identify the original recordings. The WRAM tests for room
151, map 6 and air swim also accept [verified recovery copies](native-launch-play.md#historical-test-inputs).

| Cheat | Request | Measured | Capture |
| --- | --- | --- | --- |
| Room | `0x151` | room `0x151`, three `9C` actors | `local/captures/cheat-room151` |
| Room | `0x123` | room `0x123` | `local/captures/cheat-room123` |
| Map | map 6, `0x128`, `0x1E8` | `$1F11`=6, X=`0x128`, Y=`0x1E8` | `local/captures/cheat-map` |
| Air swim | on | `$85`=1 | `local/captures/cheat-swim` |
| Invincible | on | `$1490`=0x40 | `local/captures/cheat-inv` |
| Lives | 50 | `$0DBE`=50 | `local/captures/cheat-lives` |

The room transfer uses a pipe action. It verifies the destination room
without testing the usual entrance. Both the terminal and in-game consoles
accept further commands after the startup script ends.

## Fast room entry

Both r52 launchers use turbo for room selection. If `saves/save.srm` exists
in the session directory, fast entry assumes it opens on the overworld.
A fresh session goes through the intro. `--complete-all` always selects a
fresh session and backs up the previous save on launch. `--emit` only writes
the requested script. Map-only transfers keep their fixed waits.

The room number in `$10B/$10C` can change during loading. Fast entry waits
for the requested room and then game mode `$0100 = 0x14` before disabling
turbo. An expired wait returns status 3. Individual rooms can still have
their own entrance animations.

Run `PYTHONPATH=tests python3 -B -m unittest -v test_play_native_cheats.PracticeEntryTests`
on a prepared build. The tests compare both launchers' scripts, run them on
Linux and inspect WRAM immediately at script end. The assisted room `0x0FF`
checks cover a fresh session, a copy of its save and completion flags. They
also check actor motion over the following 120 frames. The map check covers
map 6 at (296, 488). These checks cover assisted entry only.

## Live cheat console

```sh
mkdir -p local/captures
export SNESRECOMP_DUMP_DIR="$(mktemp -d "$PWD/local/captures/live-XXXXXX")"
python3 tools/play_native_cheats.py --room 0x151 --console
```

The game stays open and the terminal reads commands.

| Command | Effect |
| --- | --- |
| `invincible` | Toggle star invincibility. |
| `swim` | Toggle air swim. Every level becomes water. |
| `lives N` | Hold the life counter at N. |
| `stars N` | Queue a single bonus star write. Use `stars 99` to leave the next star to the game. |
| `music SLOT` | Request a music slot, for example `music A5`. `music off` clears it. |
| `teleport ROOM` | Enter a room, for example `teleport 0x151`. |
| `help` | Show the command list. |
| `quit` | Stop the game and exit. |

### Mechanism

The runtime patch `patches/runtime/0009-live-cheat-channel.patch` adds two
small file channels to the desktop host. The host reads them every frame.

- `SNESRECOMP_FORCE_FILE` holds per-frame writes, one `ADDR HEXBYTES` line per entry.
  The console rewrites this file for each toggle.
- `SNESRECOMP_CHEAT_SCRIPT` holds append-only commands in the host script
  grammar (`wait`, `press`, `poke`, `dump`, `turbo`, `quit`). The console appends
  one-time star writes and room transfers here.

Rebuild the host with patch 0021 for the live queue fix. A new batch
starts on the next script tick when idle. During startup or a transfer,
it waits behind the current commands. The terminal confirms queuing.
The game can subsequently change the counter, including during boot.

Run `PYTHONPATH=tests python3 -B -m unittest -v test_play_native_cheats.LiveConsoleTests`
with a prepared r52 build. A headless run checks for 99 stars on frame 2
and a later scripted value of 7 on frame 4. The host scheduler test covers
fresh, drained and busy queues, split lines, growth beyond 64 entries,
held music requests and the assisted room 151 transfer sequence. It checks
the pipe action and exit tables without claiming a room clear or an audible match.

The file channels are enabled by `--console`. From a second terminal,
use the session directory printed by the launcher and a fresh dump name.

```sh
python3 tools/live_input.py --play-dir local/play/demo11-native-product-r52 \
  --line 'press right 120' --line 'press up+b 24' --line 'dump live1'
```

The host reads `cheats.script` by byte offset. Append complete lines and use
`quit` in the launcher terminal to end the session.

Teleport writes the map and room fields and then presses Y. It assumes that the
game is on the overworld. A teleport from inside a level is not supported.

The `music` command writes `$0DDA` and `$1DFB` every frame. The result depends on
the sound driver state; treat it as a probe, not a guaranteed track change.

An invalid value prints a usage message and the game keeps running. For example,
`music 0xx48` prints `music needs a hex slot, for example music A5`.

### Historical room 151 probe

The r12 session used invincibility and scripted movement. A blind attack sequence from the right edge
does not end the fight.

The frame vertical scroll is `192`, so the orb at screen `y 86` is near world
`y 278`. Earlier position writes to `y 80` went far above the orb. The player
can stand on the crystal platform at `(180,251)`, next to the orb. A position
write into that platform blocks the jump. The sampled frame still shows a boss
attack text, not the immediate ruby prompt. This session did not establish a 9C clear.
