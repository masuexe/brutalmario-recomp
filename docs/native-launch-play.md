# Launch a native product build for play

The active product is `demo11-native-product-r52`. The three interactive
launchers, the delta builder and the Public Beta packager take their default
from `ACTIVE_PRODUCT` in `tools/restoration_targets.py`. The separate
`tools/product.py` workflow retains its historical r14 configuration.

Open settings with Esc or O. Use 1, 2 or 3 for language, 4 or W for
widescreen, 5 for the sprite limit and 6 to switch between square pixels
(8:7 display) and CRT proportions (4:3 display). The same screen lists mods.

## Commands

```sh
python3 tools/play_native_target.py
python3 tools/play_native_target.py --print-env
python3 tools/play_native_cheats.py --room 0x0ff
python3 tools/launch_native.py --lang ja
```

The first two Python entry points use `local/play/<target>/` by default.
Supply a fresh `--play-dir` to keep a separate practice profile.
`tools/launch_native.py` uses the build directory. It accepts a matching
`--rom`, a writable `--config` and trailing host arguments via `--extra`.
The default configuration is a session copy of `recomp/m1-config.ini`.
The host may persist settings there. The `rom.cfg` file caches a ROM path.

The launchers verify the ROM, the registered executable and its build receipt,
then resolve the content packs. Running the executable without the pack
environment can cause a missing `BM_SEVEN_CODE_PACK` error. On r52, a warning
about old native inputs means that an interactive build needs a rebuild
before qualification or packaging. Use the [build instructions](../README.md).

## Runtime options

| Variable | Effect |
| --- | --- |
| `BM_WIDESCREEN=1` / `0` | Force 16:9 widescreen on (`400x224`) or off (`256x224`) |
| `BM_WIDESCREEN_EXTRA=72` | Override per-side widescreen pixel margin (default `72`) |
| `BM_WS_PREFILL=0` | Disable Map16 BG1 margin prefill for A/B debugging |
| `BM_LANG=en\|ja\|auto` | Override runtime localization language |
| `BM_MOD_OVERRIDES_DIR=<dir>` | Override non-executable `BM_*` packs with exact-size files from a local directory |

Package overrides require the package's own `pack_overrides` feature.
The explicit directory override takes precedence. Empty, truncated or padded
files are rejected before any bytes reach the shared game data.

Use `--complete-all` to unlock the map or `--special-zone` to go directly
to the Special Zone with `tools/play_native_target.py`.

## Save handling

`--print-env` exits before creating files or moving a save. The all-levels
and Special Zone options move an existing `saves/save.srm` to
`saves/save.srm.before-cheat`, then use the next available numeric suffix
(`.1`, `.2`, etc.) for subsequent backups. The packaged launchers follow
the same rule. If the backup fails, practice launch stops. The POSIX backup
requires filesystem support for hard links. A later startup failure can
leave the previous save at the backup path.

Other practice commands and custom scripts can use the current save.
Keep the game closed when restoring a backup and retain any newer save
under a separate name first. Concurrent play in the same profile is unsupported.

## Historical test inputs

Historical tests look for a complete group under
`local/recovered-captures/<group>/` before using `local/captures/<group>/`.
Keep all files in a group from the same capture. Verify the archive index
and the individual file hashes before installing a recovered group. The
three practice WRAM tests also check their original SHA-256 values. A missing
fixture may skip a test. An altered fixture must fail its identity check.

The r50 through r52 session tests write fresh directories under
`local/captures/`. Their receipts identify the scripts, ROM and binary.
The room 0FF test uses practice teleportation and observes actor motion.
It covers this entry and does not establish an unassisted boss clear.
