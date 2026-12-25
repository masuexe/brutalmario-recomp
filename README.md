# Brutal Mario Recomp

A native PC port of carol's Brutal Mario / Super Kitiku Mario, with separate original-version baselines and a cross-version content-restoration track. The active Public Beta target is **`demo11-native-product-r54`** (all 71 native content packs, bilingual EN/JA runtime localization, Demo 7 English Overworld names, native SNESRecomp mod runtime, opt-in 16:9 widescreen with Map16 BG1 margin prefill, the room 0A5 sprite 7F ChangeMap16 fix, and verified legacy `$21..$24` custom sprite music remaps).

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
Provide these two inputs for the active product. The default paths are
relative to the repository root. Both files stay outside Git.

| Input | Default path |
| --- | --- |
| Your unmodified US SMW ROM, optionally with a 512-byte copier header | `../roms/Super Mario World (U) [!].smc` |
| `patch/brutalmario.bmpatch` from either r54 Public Beta ZIP | `local/inputs/active/brutalmario.bmpatch` |

With the upstream checkouts in place, run this once in a fresh workspace.
Preparation checks the [release pins](config/products/active.json) and
stages the ROM and 71 packs. It needs no earlier product directories.

```sh
target=demo11-native-product-r54
python3 tools/native_preflight.py --stage prepare &&
  python3 tools/prepare_product.py &&
  python3 tools/m1.py --target "$target" scaffold &&
  python3 tools/m1.py --target "$target" generate
```

For an existing generated build, start here. The active suite fails if a
required test skips. Keep both inputs at the default paths for this suite.

```sh
python3 tools/native_preflight.py &&
  python3 tools/m1.py --target demo11-native-product-r54 build &&
  python3 tests/active_suite.py
```

See [release inputs and historical replay](docs/content-restoration.md#active-product-inputs)
for other input paths, the optional archive audit and older recipes.

To create both ROM-free ZIPs from WSL with MSVC and the Windows SDL3
dependency available, run `python3 tools/package_public_beta.py`. Use a
fresh `--out-dir` for each subsequent run. The packager checks host and
source identities even when two products share the same ROM.
With both builds available, run the optional
[Linux and Windows practice regression](docs/windows-practice-cheats.md#cross-platform-practice-regression)
with `python3 -B tests/practice_parity.py`.

## Documentation

- [Guides and historical checks by topic](docs/README.md)
- [Restoration roadmap and evidence](docs/content-restoration.md)
- [Native content expansion](docs/native-content-expansion.md)
- [Official versions and inputs](docs/versions.md)
