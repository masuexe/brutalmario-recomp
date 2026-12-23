# Native full sprite gap target review

## Result

The recipient holds 54 custom sprite slots with the type-0 placeholder record.
Forty of those slots hold a type-1 record in an official donor. This target
carries 35 of them at once. Each record keeps its type-1
layout and each code block keeps its low 16 address bits.

On 2026-12-22 all 22 required actor samples across 11 rooms matched the
official donors on one build. These are forced pipe-entry fixtures for
`demo11-native-sprite-full`. They do not qualify the active r52 product,
movement or a course pass.

## Records

The target carries the slots `10` to `14`, `0F`, `19`, `22`, `3B`, `55`, `92`,
`A0`, `9D`, `93`, `7E`, `79`, `76`, `66`, `5D`, `4A`, `3F`, `3D`, `3C`, `38`,
`36`, `32`, `31`, `2D`, `23`, `20`, `1C`, `9B`, `9C`, `2C` and `7F`.

Thirty-three blocks come from `cheap-demo` and two from `mazo`.

Slot `2C` writes to one address in the module bank. A write to ROM has no
effect, so the recipe records that operand in `ignored_operands` and needs no
data.

Slot `7F` reads two bytes with `LDA $BEA8,X` and `LDA $BEA9,X`, where
`X = $1933 * 2`. The index stayed `0` in the donor capture of room `0A5`, so
the code reads one 16-bit table entry.

The recipe now holds a `data_appendix` of 128 bytes from `24:BEA8`. The pack
grows to 1,641 bytes and the two operands point to the appendix at `A8DA`.
The `0A5` run logged 81,489 resolutions and 13,732 page instructions
for bank `B4`. The two
persistent actors match the donor in both samples. The donor creates one more
actor in the later sample.

The instruction `PEA $804C` is not a data address. It passes the custom sprite
id `0x4C` to the SpriteTool spawn entry `00:C0FB` with the flag `0x8000`. The
analyzer no longer treats a `PEA` or `PER` operand as an address.

## Packs

The target mounts 37 packs: one code block for each record, the sprite 9E code
block and the graphics block. The 37 bank views cover `A4` to `C9`,
excluding `A6`.

## Built target

| Item | Value |
| --- | --- |
| Target ROM | `78c4647d9d47026d7fd3316c2efda31bb3ec71d7d21e951274b9acb658414cc0` |
| Binary | `BrutalMarioDemo11NativeFullSpriteGapsSNESRecomp` |
| Binary SHA-256 | `43c3df3efad5a756215421955aeb40fa8814bf2b80605cb4fde1b72fe242b640` |

## Room result

The replay covers 37 room pairs and six additional one-frame series.
All 43 native runs used the ROM, binary and 37 packs listed above. The
reference host used `cheap-demo` except for `151` and `190`, which used
`mazo`. Each pair used the same tracked script. The native host
also enabled turbo. All 1,256 WRAM dumps matched their archived hashes.

The old report combined 35 native captures from three earlier builds
with eight from the listed build. The fresh replay reproduced its entry,
stall, open-room and phase measurements. The table counts the required
entry samples. The slots column identifies the records under review.

| Room | Slots | Samples matched |
| --- | --- | ---: |
| `00D` | `92` | 2 of 2 |
| `05D` | `3F` | 2 of 2 |
| `083` | `A0` | 1 of 1 |
| `087` | `20` | 1 of 1 |
| `08B` | `32` | 2 of 2 |
| `0AF` | `55` | 2 of 2 |
| `142` | `3C` | 2 of 2 |
| `147` | `4A` | 2 of 2 |
| `155` | `11`, `12`, `31` | 4 of 4 |
| `15D` | `2D` | 2 of 2 |
| `160` | `23` | 2 of 2 |

The comparison uses `(slot, sprite, custom, x, y)`. Rooms `083`, `087` and
`0AF` start in mode `0x13` on the donor and `0x14` on the target. Their actor
rows still match at `r1`. The separate `later_samples` field records two
differences at `r2` outside the original acceptance window.

- In `083`, slot 9 has Y 38 on the donor and 75 on the target.
- In `087`, slots 7, 8 and 9 have X positions 189, 189 and 61 on the donor
  and 144, 194 and 66 on the target.

Every native run reported all 37 bank summaries and completed without
`BRK`. A bank summary alone does not prove execution of that module.

## Unchanged routes

On 2026-12-22 both `demo11-native-sprite-full` and the original
`demo11-native-product` matched `demo11-native-sprite9e` at every scripted
WRAM dump. These runs use map shortcuts. The sky and forest scripts also
force invulnerability, and the forest script forces player positions.
They cover specific samples, without establishing an unassisted clear.

| Route | Active room and checkpoint | Sprite-full | Merged product |
| --- | --- | ---: | ---: |
| `demo11-s004-entry` | `004` at `s004` | 1/1 | 1/1 |
| `demo11-sky-visuals` | `009` at `active` | 11/11 | 11/11 |
| `demo11-forest-attack` | `003` at `resolved3` | 20/20 | 20/20 |

Run these commands with the three installed builds. Add `--check` to
verify existing evidence without starting the hosts.

```
python3 tools/qualify_gap_regression.py
python3 tools/qualify_gap_regression.py --gap demo11-native-product
```

The tool stores each capture under `local/gap-regression/<target>/<route>/`
and each comparison in `<target>/report.json`. It checks the installed ROM,
binary, configuration, mounted packs, scripts, logs and complete dump sets
before reuse. For a changed build or damaged capture, use
`--directory local/<new-directory>` to run separately. A partial route
selection has its own report. The two regression tests recheck the default
captures and reports. The older JSON files in `local/reports/` remain
historical evidence only. All original per-point hashes were reproduced.
The old sprite-full report SHA-256 is
`4c0f8d59ecf304f85be7b5d318134cc8607457992f402aebb85c483e1e86559b`.

## Frozen rooms

The forced pipe scripts for `085`, `091`, `0A2`, `0BA`, `0BB` and `0F3`
stall on both the native sprite-full build and the unmodified Demo 1-1
ROM. The 2026-12-22 reference replay added `091` and ran the shared
script for every room. The two hosts reached the requested rooms but
held mode `0x12` at both samples. The counter below combines WRAM
bytes `$13` and `$14` in little-endian order.

| Host | Mode | Counter at r1 | Counter at r2 |
| --- | --- | ---: | ---: |
| Reference Demo 1-1 | `0x12` | 62981 | 62981 |
| Native sprite-full | `0x12` | 63492 | 63492 |

The reference emulator advanced from frame 3783 to 3883. The separate
`room0BB-fine` script still shows the previous room at `f140` and `f150`.
All 22 samples from `f160` through `f370` held the same room, mode and
counter at emulator frames 3663 through 3873, ten frames apart.

These stalls occur without the native patches. The cause remains open.
The donor reached `0x14` with a changing counter. Comparing stationary
actors here cannot qualify their behavior. Normal entry from the map
remains untested by these fixtures.

Run `python3 tools/qualify_emu_freeze.py` with the installed Demo 1-1
base, snesref and Snes9x. It uses `snes9x_echo_buffer_hack=enabled`.
Add `--check` to verify the seven captures and recompute the report in
`local/emu-freeze/` without starting the emulator. Use
`--directory local/<fresh-directory>` for another run.
The five original scripts and all 42 WRAM dumps matched their archived
hashes. The original five-room report remains at
`local/reports/native-sprite-emu-freeze.json`, SHA-256
`18edf8719d7f90fbd5fcfbce5cc684554a34317f59104918bfa737ede603b134`.

In an earlier entry sweep for rooms `085`, `0A2`, `0BA`, `0BB` and `0F3`, only `19d8 04`
loads the intended room, and that value freezes the runtime. The values `00`,
`01`, `02` and `05` load room `<room>+0x100` at mode `0x14`.

A manual write of `$0DAE = 0x0F` does not end the freeze, so the palette fade
counter is not the cause.

The baseline target `demo11-native-sprite9e` shows the same stall in rooms
`085` and `0BB`. The gap records therefore do not cause the stall. In room
`0BB` both hosts hold the same actor rows from frames 200 to 240 in mode
`0x12`. The donor then moves, and the target does not.

The qualification tool now rejects a room as exact when the target stays below
mode `0x13`. This rule removed rooms `0BA` and `0F3` from an earlier claim.

## One-frame series

Offsets maximize equal actor rows over overlapping samples. A negative
offset pairs the donor frame with an earlier native frame. The comparison
includes loading frames and ignores mode. In `091` and `0A2` all overlapping
rows match while the native side stays in mode `0x12` throughout the scan.

| Room | Offset | Equal dumps | Mismatched donor frames |
| --- | ---: | ---: | --- |
| `0A5` | -29 | 29 of 32 | 489 to 491 |
| `091` | -28 | 53 of 53 | none |
| `0A2` | -26 | 55 of 55 | none |
| `0B5` | -29 | 41 of 52 | 189 to 199 |
| `190` | 18 | 58 of 63 | 199 to 203 |
| `151` | -1 | 69 of 80 | 230 to 240 |

## Mazo actor state in the historical sprite-full build

The offset for `190` excludes the first donor samples with three actors.
The table uses unshifted tags `h160` through `h240` (script frames 3663
through 3743). The separate shared scripts sample `r1` and `r2` at frames
3783 and 3883, with both hosts in gameplay mode `14` hex.

| Room | Custom ID | First additional donor slots | Donor / native mode at that tag (hex) | Donor / native actors at r1 | At r2 |
| --- | --- | --- | --- | --- | --- |
| `151` | `9C` | 7 at `h230` | `12` / `13` | 2 / 1 | 3 / 1 |
| `190` | `9B` | 6 and 7 at `h229` | `14` / `13` | 3 / 1 | 5 / 1 |

Across these 332 dumps, slot 0 is inactive. WRAM `$1504` holds 2 on
the donor and 0 on the native host. The original actor occupies slot 9,
where `$1504+9` (`$150D`) holds 0 on both hosts. In room `190` the
native actor already has `$C2+9` (`$CB`) equal to 1 at both gameplay
samples without a forced write. Raw `$C2` stays 0.

Both main routines set the data bank with `PHK/PLB` and call code that
loads `$1504,X`. The load is at `1E:EFF7` for 9B and `22:8096` for 9C.
The installed copies use `C8:EFF7` and `C9:8096`. These banks lack the
donor banks' low WRAM mirror. A WRAM dump alone cannot establish the
value read by the CPU. See the separate [Mazo relocation tests](native-mazo-9bc-relocation.md)
and [mapping investigation](native-lowmirror-restoration.md) for later builds.

### Controlled writes

For each room the native replay waits two frames or writes 2 to `$1504`
or `$150D` immediately after `h226` (frame 3729). The wait matches the
time taken by the scripted write. All 69 preceding dumps per run match.
Across four comparisons with the wait controls, only the written byte
differs at all 64 post-write samples (`h227` through `h240` at frames
3732 through 3745, then `r1` and `r2` at 3785 and 3885). Only slot 9
is active at those samples. These assisted runs test one write time
on this historical build. They do not establish the cause of the missing
actors or what happened between samples.

## Room list differences

Run the static audit from the repository root with the following commands.

```sh
python3 tools/audit_room_lists.py
PYTHONPATH=tests python3 -m unittest -v test_sprite_full.RoomListTests
```

The audit verifies the pinned `cheap-demo`, `mazo` and `demo11-native-sprite9e`
ROMs. It checks each recipe against the donor record and its room list
before comparing each donor list with the recipient's list. These are the
rooms where the donor places a slot. For example, slot `93` contributes
donor room `001` even though the recipient places it in `181`.

The 35 slots yield 63 distinct slot and room pairs across 51 rooms. The
schema 2 report at `local/reports/native-sprite-full-lists-v2.json` stores
an array of comparisons per room, sorted by slot. Seven rooms contain
multiple slots. A room counts as identical only if every comparison matches.

| Result | Rooms |
| --- | ---: |
| Identical lists | 47 |
| Different lists | 4 |

The four differences are `001`, `075`, `086` and `15E`. Room `001` holds an
empty list in the recipient (2 bytes against 23 in the donor). The other
three rooms hold different placement data. List equality alone cannot
establish that an actor runs.

The historical `local/reports/native-sprite-full-lists.json` has SHA-256
`028e7bb586ade29b6a18b0d4e8a8cb3963e8f7e61255b4902993a2a29ba425dd`.
It records one slot per room for 49 rooms. The current recipes also cover
`05B` (slot `2C`) and `0A5` (slot `7F`). Both lists match. Tests recompute
the current comparisons without requiring either historical JSON file.
When available, each old report is checked against its original digest
and all 49 rows are matched to the new comparisons.

## Jump review

An earlier review tracked `JSR` and self-bank `JSL` targets. It did not track a
`JMP` that leaves the block. The analyzer now stops at a bank-local `JMP` or
`JSR` target outside the block unless the recipe declares that site in
`external_entries`.

Slot `7F` tail-jumps with `JMP $C0FB` in long mode to `00:C0FB`. The donor and
the recipient hold the same 16 bytes at that address, so both hosts call the
same code. A scan of all 35 recipes finds no undeclared jump.

## Open behaviour

The `open_rooms` comparison uses `r2`. Only `110` and `13C` have equal
actor rows there. The following counts explain some of the differences.

| Room | Donor actors | Target actors |
| --- | ---: | ---: |
| `001` | 1 | 0 |
| `075` | 3 | 1 |
| `163` | 4 | 3 |
| `05B` | 2 | 1 |
| `0A5` | 3 | 2 |
| `151` | 3 | 1 |
| `190` | 5 | 1 |

## Reproduction

Use the prepared sprite-full target, its matching build receipt, the two
official donor ROMs and the pinned Snes9x frontend and core. Create each replay
once in a fresh directory and use `--check` to verify it in place.

```
python3 tools/replay_sprite_full.py local/sprite-full-replay
python3 tools/replay_sprite_full.py --check local/sprite-full-replay
python3 tools/replay_sprite_state.py local/sprite-state-replay
python3 tools/replay_sprite_state.py --check local/sprite-state-replay
python3 -m unittest discover -s tests -p test_sprite_full.py -v
```

The reference runs set `snes9x_echo_buffer_hack=enabled`. With default
options the two `mazo` room fixtures remained in mode `0x11` at `r2`.
With this option they reached `0x14`. The verifier checks the host,
packs, script, completion log, dump hashes and room before comparing rows.
Each capture has a receipt. The report includes the receipt hashes, so
new paths and runtime timings in logs can change the report digest.

The reviewed `report.json` SHA-256 values are
`5ab69958823d3bb7fd42836224b1f3851df9f9bf4f4464c8e3d58f1f9dfa5639`
for `sprite-full-replay` and
`39909a4c2b77190a57eff4cb15091fe89c683dbdecd4884a0830be96d060be50`
for `sprite-state-replay`.

The historical tool `tools/qualify_sprite_full_gap.py` reproduces the old
mixed-build format from separate archived inputs. Both hosts must supply
every required entry sample and each full phase series before alignment.
Stall checks require `r1` and `r2` in the requested room, logged 100 frames
apart. A stall requires an unchanged game mode and counter. The old report
`local/reports/native-sprite-full-final.json` has SHA-256
`1a04206364c2cdbf53fb8abefa7aa743f011dff4ee42fe8059d82a9c938d929e`.
