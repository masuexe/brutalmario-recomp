# Windows practice cheats

## Active product

For regular play, use the Windows ZIP from the
[Public Beta packager](../README.md#build-and-test). For practice from WSL,
select r52 explicitly. The default remains the historical
`demo11-overworld-music` target.

Start with a prepared Linux build and the packager's Windows toolchain
(MSVC and the prebuilt SDL3 dependencies). Build the Windows host once,
then launch a session.

```sh
PYTHONPATH=tools python3 -c 'from package_public_beta import build_windows_game_binary as build; build("demo11-native-product-r52")'
python3 tools/play_windows_target.py --target demo11-native-product-r52 --room 0x0FF
```

The launcher verifies the Windows build receipt and ROM. An `--exe` override
must match the verified build. It runs an unchanged temporary copy in
`local/play/<target>-windows` or `--play-dir` so key bindings stay with the
session. WSL passes Windows paths for the ROM, script, config and content
packs. The launcher adds pack variables to `WSLENV`.

See [practice options and entry checks](native-player-cheats.md#options).
Windows also accepts `--music SLOT` to hold the requested music slot.
`--menu`, `--console` and `--lang` belong to the Linux launcher.
`--emit PATH` writes a script without requiring a build. `--dry-run`
checks the build and prepares session files. Neither option moves saves.
An actual r52 launch with `--complete-all` backs up the previous save
before starting the host.

## Cross-platform practice regression

From WSL, prepare the Linux and Windows builds above, then run

```sh
python3 -B tests/practice_parity.py
```

This optional check verifies the active ROM, both hosts and their content
packs. It runs both launchers with `--emit`, compares their scripts and
replays the same inputs on both hosts with headless SDL. The Linux-only
active suite still works without a Windows build.

The 11 cases cover fresh entry, two generated saves, fixed waits, completion
flags with both entry modes, stars, map 6, room 151 and two invincibility
and air-swim combinations. The test adds turbo for fixed waits and map
transfer. It checks frame numbers and compares all 128 KiB of WRAM at
script end, 60 frames later and 120 frames later. It also checks the
requested state and actor movement in room 0FF.

Each run prints a new directory under `local/captures/`. It contains the
host identities, emitted and replayed scripts, per-session receipts, logs,
saves and dumps. The check uses assisted transfers and isolated profiles.
It does not test manual traversal, packaged launchers or save backup timing.

## Historical r14 workflow

```sh
python3 tools/play_windows_target.py --target demo11-overworld-music
```

Historical targets keep fixed waits by default. For fast room entry, pass
`--fast` and add `--existing-save` if the file opens on the overworld.
Use a dedicated play directory. The historical launcher leaves any existing
save in place even with `--complete-all`.

For the historical music repair the launcher copies the shipped r14 binary
and replaces its three baked ROM digests (launcher, program and mod catalog).
This depends on unchanged generated code. The repair changes four data bytes.
The identity rewrite cannot update compiled game logic.

### Historical results

These results come from headless runs on Windows with `SDL_VIDEODRIVER=dummy`
and the shipped Windows executable after the digest rewrite.

| Check | Result |
| --- | --- |
| ROM accepted | Start completes with exit code 0 |
| Map transfer | `$1F11` = 2, X = 296, Y = 488 |
| Room transfer | `$10B` = 0x151, game mode 0x14 |
| Invincibility | `$1490` = 0x40 |
| Water physics | `$85` = 0x01 |
| Completion flags | `$1F02` = 0xff |
| Life counter | `$0DBE` = 0x32 |
| Music slot | `$1DFB` = `$0DDA` = the requested slot |
| World 6 map music | `$1DFB` = 0x23 |
| World 4 map music | `$1DFB` = 0x22 |

The two music rows match the corrected overworld table. See
`docs/demo11-overworld-music.md`.

The original performance and console restrictions applied to that bundle.
See the [later console and performance checks](windows-console-performance.md).
