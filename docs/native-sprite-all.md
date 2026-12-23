# Native all-gap combined target review

## Result

This target carries every `cheap-demo` gap record that has an install so far:
11 records. It also carries slots `10` to `14`, which the first combined target
`demo11-native-sprite10-14` holds alone.

Four rooms now match the donor in every captured sample: `12D`, `155`, `158`
and `15C`. Room `155` needed slot `3B`, which only this target provides.

## Records

| Slot | Install offset | Code view | Rooms |
| --- | ---: | --- | --- |
| `0F` | `1606498` | `AE:EFE6` | `085`, `110` |
| `10` | `1606514` | `A4:A61F` | `12D`, `156`, `157`, `15B`, `15C` |
| `11` | `1606530` | `AA:B03C` | `155`, `156`, `158`, `159` |
| `12` | `1606546` | `AB:9253` | `155`, `157`, `159`, `15B`, `15C` |
| `13` | `1606562` | `AC:C3E4` | `157`, `15C`, `15D` |
| `14` | `1606578` | `AD:8000` | `157`, `15C` |
| `19` | `1606658` | `AF:F6C4` | `000`, `100` |
| `22` | `1606802` | `B0:E042` | `075`, `088` |
| `3B` | `1607202` | `B1:9587` | `13F`, `141` |
| `55` | `1607618` | `B2:B9F4` | `0AF`, `0B1`, `0B3`, `0B5`, `0B6` |
| `92` | `1608594` | `B3:DEB3` | `00D`, `162`, `163`, `164`, `165`, `166` |

Each record keeps the type-1 layout. Each code block keeps its low 16 address
bits and changes its bank byte only. No record needs a dispatch table or a
source-bank call patch.

## Packs

The target mounts 13 packs: 11 code blocks, the sprite 9E code block and the
graphics block. The code banks are `A4`, `AA` to `AF` and `B0` to `B3`.

## Built target

| Item | Value |
| --- | --- |
| Target ROM | `bba8a831eedf675d598ce1d9ed4e593f33fa613b216e62585c5c8e88bd2a6169` |
| Binary | `BrutalMarioDemo11NativeAllSpriteGapsSNESRecomp` |

## Room result

This comparison uses the [same 25 entry samples](native-sprite-10-14.md#room-result)
as the five-record target, including the corrected donor timing for `157`.
The counts below compare actor rows before any phase adjustment.

| Room | Samples matched | Note |
| --- | ---: | --- |
| `12D` | 3 of 3 | exact |
| `155` | 4 of 4 | exact, and only this target holds slot `3B` |
| `156` | 1 of 3 | phase-exact at a 22-frame offset |
| `157` | 2 of 3 | phase-exact except one frame |
| `158` | 3 of 3 | exact |
| `159` | 2 of 3 | phase-exact at a 26-frame offset |
| `15B` | 2 of 3 | phase-exact at a 24-frame offset |
| `15C` | 3 of 3 | exact |

The run reports no `BRK` and 13 module views: `A4`, `A5`, `AA` to `AF`, `B0` to
`B3` and `B6`.

## Load phase

The forced pipe scripts sample the game mode and actor rows every two
frames. Each host must supply all 60 samples in the requested room, from
`g200` through `g318`. The tool aligns the two series and compares all 20
donor samples from `g280` through `g318` with their native counterparts.
Missing samples or an offset that leaves part of this window uncovered
stop qualification. The labels are script tags, not emulator frame numbers.

| Room | Offset | Steady frames | Mismatched frames | Result |
| --- | ---: | ---: | ---: | --- |
| `156` | -22 | 20 | 0 | phase-exact |
| `157` | -18 | 20 | 1 | one frame differs |
| `159` | -26 | 20 | 0 | phase-exact |
| `15B` | -24 | 20 | 0 | phase-exact |

The 2026-12-22 replay reproduced the four offsets and the single difference.
At donor `g302` and native `g284` in room `157`, the mode is `0x12` on
the donor and `0x13` on native. The actor rows match. Slot 9 moves from
Y 288 to 336 on both hosts between the previous sample and this pair.
The preceding and following pairs match in both mode and actor rows.
All four comparison windows cover loading modes `0x12` and `0x13`.
These checks do not establish parity during active play.

## Reproduction

Use the [combined entry replay](native-sprite-10-14.md#entry-replay)
to capture and verify all eight rooms. The historical report below
also requires the archived load-phase captures.

```
python3 tools/m1.py --target demo11-native-sprite-all scaffold
python3 tools/m1.py --target demo11-native-sprite-all generate
python3 tools/m1.py --target demo11-native-sprite-all build
python3 tools/m1.py --target demo11-native-sprite-all native --script recomp/inputs/sprite12-room155-shared.script --capture spriteall-155-native-v1
python3 tools/qualify_sprite_all_gap.py
```

The qualification tool is `tools/qualify_sprite_all_gap.py`. Its report is
`local/reports/native-sprite-all-final.json`, SHA-256
`4452932d1d055fb82cfa4524f26a657a783b45219e37c56d30dd144503f69c60`.

For an independent phase replay, use the installed eleven-record target,
the `cheap-demo` donor and Snes9x with `snes9x_echo_buffer_hack=enabled`.
The first command needs a fresh directory. The second checks the host
identities, scripts, dump timing, WRAM and report without starting the hosts.

```
python3 tools/qualify_phase_alignment.py --replay local/sprite-phase-replay
python3 tools/qualify_phase_alignment.py --check local/sprite-phase-replay
```

With archived inputs, running the tool without either option reproduces
`local/reports/native-sprite-phase.json`, SHA-256
`c5a16ab42fa980b8c4f7dbc107a9927f1fed5ea8091d40315e26e8d29f97ff67`.
Selected rooms get a separate report by default. The replay matched all
496 archived WRAM hashes across eight captures, including map and castle
checkpoints.

## Limits

This document claims the static review, the built target and entry parity for
four rooms. It does not claim the other four rooms, movement, a course pass or
a clear. The sprite graphics review stays open.

The phase test in `tests/test_sprite_all.py` recomputes the replay and
compares it with both historical reports when available.
