# Brutal Mario Recomp

A native PC port of carol's Brutal Mario / Super Kitiku Mario, with separate original-version baselines and a cross-version content-restoration track. The active Public Beta target is **`demo11-native-product-r52`** (all 71 native content packs, bilingual EN/JA runtime localization, Demo 7 English Overworld names, native SNESRecomp mod runtime, and opt-in 16:9 widescreen with Map16 BG1 margin prefill).

## Play

With a prepared native build, start from the repository root. For a packaged
build, use `play.sh` on Linux or `启动游戏.bat` on Windows. First launch
requires your own US Super Mario World ROM.

```sh
python3 tools/play_native_target.py
BM_WIDESCREEN=1 python3 tools/play_native_target.py --lang en
python3 tools/play_native_cheats.py --room 0x0FF --invincible --air-swim
```

Press **Esc** or **O** for settings and **backquote** for the in-game
console. For practice, use a separate `--play-dir`. The all-levels and
Special Zone options back up an existing save before starting.

- [Launchers, save paths and backups](docs/native-launch-play.md)
- [Room and map transfers, practice scripts and terminal commands](docs/native-player-cheats.md)
- [In-game console](docs/native-cheat-console.md)

## Build and test

Use Python 3.12 and the [pinned M1 toolchain](docs/m1.md#pinned-inputs-and-tools).
The repository excludes ROMs, original patches, external modules and upstream
checkouts. Start with a read-only check for the stage you need.

| Command | What it checks |
| --- | --- |
| `python3 tools/native_preflight.py --stage recipes` | Registered targets, recipe links and music manifests. Works without local game files. |
| `python3 tools/native_preflight.py --stage prepare` | Inputs, patches and existing outputs for r52 from r51 by default |
| `python3 tools/native_preflight.py` | Staged ROM and packs, upstream pins, runtime patches, tools and generated sources for an incremental build |
| `python3 tools/native_preflight.py --stage history` | Every local ROM along the selected base chain. This optional audit is independent of the build. |

Append `--json` for expected paths and hashes. A failed check returns a nonzero
status. Use the preparation block in a new workspace with the verified
inputs. The scaffold step requires a fresh experiment directory.

```sh
target=demo11-native-product-r52
python3 tools/native_preflight.py --stage prepare &&
  python3 tools/prepare_product.py &&
  python3 tools/m1.py --target "$target" scaffold &&
  python3 tools/m1.py --target "$target" generate
```

To [rebuild a range from r46 or later](docs/content-restoration.md#preparing-products-r47-through-r52),
pass the same `--from-target` and `--target` to both preparation commands.

For an existing generated build, start here.

```sh
python3 tools/native_preflight.py &&
  python3 tools/m1.py --target demo11-native-product-r52 build
python3 -m unittest discover -s tests -v
```

To create both ROM-free ZIPs from WSL with MSVC and the Windows SDL3
dependency available, run `python3 tools/package_public_beta.py`. Use a
fresh `--out-dir` for each subsequent run. The packager checks host and
source identities even when two products share the same ROM.

## Documentation

- [Guides and historical checks by topic](docs/README.md)
- [Restoration roadmap and evidence](docs/content-restoration.md)
- [Native content expansion](docs/native-content-expansion.md)
- [Official versions and inputs](docs/versions.md)
