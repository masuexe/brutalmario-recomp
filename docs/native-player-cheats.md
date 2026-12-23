# Runtime practice cheats for the native product

## Start a practice session

`tools/play_native_cheats.py` starts the product build with practice cheats.
Choose a room or map position and optionally hold invincibility or air swim.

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
| `--map M --x X --y Y` | Place the player on a map position |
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

A room transfer enters the map 6 lower-left node first, then writes `$19B8`,
`$19D8`, `$94` and `$71`. The screen changes after the fade.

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

Room selection uses turbo during startup and waits for each required game
mode. A fresh file goes through the intro. An existing file loads the
overworld directly. The all-levels option starts with a fresh file after
backing up the previous one. The script checks the destination in
`$10B/$10C` and disables turbo on arrival. An expired wait returns status 3.
Use `--legacy-entry` for the older fixed waits.

The historical room 190 fixture reached its destination in 1,807 frames
with fast entry and 2,789 frames with fixed waits.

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
