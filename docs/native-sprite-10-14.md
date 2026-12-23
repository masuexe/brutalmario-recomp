# Native sprite 10 to 14 combined target review

## Result

Earlier targets carried one gap record each. A room that places several gap
slots cannot show full actor parity in such a target. This target carries five
records at once: slots `10`, `11`, `12`, `13` and `14` from `cheap-demo`.

Three rooms now match the donor in every captured sample: `12D`, `158` and
`15C`.

## Records

| Slot | Record | Install offset | Code view |
| --- | --- | ---: | --- |
| `10` | `01360080398391002ea6a4d1a6a40000` | `1606514` | `A4: A61F` |
| `11` | `01360000f8a22d454bb0aa06b1aa0000` | `1606530` | `AA: B03C` |
| `12` | `01361080388101046292ab8092ab0000` | `1606546` | `AB: 9253` |
| `13` | `012200003b131944f3c3ac17c4ac0000` | `1606562` | `AC: C3E4` |
| `14` | `01360080388311440f80ad7080ad0000` | `1606578` | `AD: 8000` |

Each record keeps the type-1 layout. Each code block keeps its low 16 address
bits and changes its bank byte only.

## Packs

The target mounts seven packs. Five carry one code block each. The other two
carry the sprite 9E code block and the graphics block.

| Variable | Bank |
| --- | --- |
| `BM_SEVEN_CODE_PACK` | `A4` |
| `BM_SEVEN_CODE_PACK_2` | `AA` |
| `BM_SEVEN_CODE_PACK_3` | `AB` |
| `BM_SEVEN_CODE_PACK_4` | `AC` |
| `BM_SEVEN_CODE_PACK_5` | `AD` |
| `BM_NATIVE_SPRITE_PACK` | `A5` |
| `BM_NATIVE_GRAPHICS_PACK` | `B6` |

The runtime loads each pack from its own environment variable. The tool
`tools/native_sprite_gap.py` reads the key `manifests` and builds one pack for
each record.

## Built target

The target is `demo11-native-sprite10-14`. Its config is
`config/restorations/demo11-native-sprite10-14.json`.

| Item | Value |
| --- | --- |
| Target ROM | `1a0cc34578cb65da83d666a91369f632962dee5f6c0e178f5d0e90558aff55f0` |
| Binary | `BrutalMarioDemo11NativeSprites10To14SNESRecomp` |

## Room result

The five- and eleven-record targets use the same forced pipe entry scripts.
Each host must supply all 25 samples across eight rooms, including all three
in `15C`. Room `155` uses frames 3783, 3933, 4083 and 4224. The other rooms
use 3783, 3883 and 3983. Each log must show a quit at the final sample.
WRAM must identify the requested room in mode `0x13` or `0x14`. The counts
compare actor rows only. A frame with no active actors is a valid sample.

For `157`, use the `cheap-demo` capture `sprite10-157-donor-v2` from
`sprite10-room157-shared.script`. The older comparison used a 150-frame
interval on the donor and 100 on native. Matching the interval at 100
frames reproduced the same actor rows and both original report hashes.

| Room | Samples matched | Note |
| --- | ---: | --- |
| `12D` | 3 of 3 | exact |
| `155` | 3 of 4 | the fourth sample also places slot `3B` |
| `156` | 1 of 3 | the later samples differ in slot 11 X |
| `157` | 2 of 3 | the first sample differs in slot 11 spawn |
| `158` | 3 of 3 | exact |
| `159` | 2 of 3 | the first sample differs in slot 10 spawn |
| `15B` | 2 of 3 | the first sample differs in slot 10 spawn |
| `15C` | 3 of 3 | exact |

The first sample often differs because a later slot spawns one frame earlier in
the target. The later samples then agree.

The run reports no `BRK` and seven module views: `A4`, `A5`, `AA`, `AB`, `AC`,
`AD` and `B6`.

## Entry replay

Use the installed five- and eleven-record builds, the official `cheap-demo`
donor and Snes9x with `snes9x_echo_buffer_hack=enabled`. The first command
creates a fresh directory with eight donor runs and sixteen native runs.
The second checks that directory without starting the hosts.

```sh
python3 tools/replay_sprite_entries.py local/sprite-entry-replay
python3 tools/replay_sprite_entries.py --check local/sprite-entry-replay
```

The replay verifies the installed hosts, mounted packs, scripts, logs,
module banks and WRAM against the capture receipts. It then recomputes
both entry reports and compares them with the saved replay report.
The tests check every room's match count and compare the actor rows
with the historical reports when available. Without a replay, the two
entry tests skip and print the capture command.

For `156`, the original donor and native scripts differ in their comments.
The replay checks that the commands match before adding native turbo.
The 2026-12-22 replay reproduced all 123 archived WRAM dumps, including
the map and castle checkpoints. The eleven-record load phase has a
[separate replay](native-sprite-all.md#load-phase).

## Historical report

```
python3 tools/m1.py --target demo11-native-sprite10-14 scaffold
python3 tools/m1.py --target demo11-native-sprite10-14 generate
python3 tools/m1.py --target demo11-native-sprite10-14 build
python3 tools/m1.py --target demo11-native-sprite10-14 native --script recomp/inputs/sprite12-room155-shared.script --capture sprite1014-155-native-v1
python3 tools/qualify_sprite1014_gap.py
```

The qualification tool is `tools/qualify_sprite1014_gap.py`. Its report is
`local/reports/native-sprite1014-final.json`, SHA-256
`38cfaa2f3d5d7d4356d8346d0f2122b298381b275ea220cf7a0f4d34c7f19a83`.

## Limits

This document claims the static review, the built target and entry parity for
three rooms. It does not claim the other five rooms, movement, a course pass or
a clear. The sprite graphics review stays open.

The regression tests are in `tests/test_sprite_10_14.py` and
`tests/test_sprite_gap_checks.py`.
