# Native sprite 95 module review

The [ordinary fifth-trial platform route](native-sprite95-trial5-route.md)
now qualifies the shell/upper-passage/vine/far-door segment without immunity
or a far-door teleport. Earlier player-position fixtures remain explicit.

The [fifth-trial checkpoint](native-sprite95-trial5.md) now qualifies real
switch/Koopa/shell interactions and the172 far door's return to16E, awarding
one Dragon Coin. Position-assisted segments remain explicit; no full course,
five-coin completion or save claim follows from this checkpoint.

## Current cumulative room qualification (2026-10-30)

The [fresh six-room and five-door checkpoint](native-sprite95-current-rooms.md)
uses `demo11-native-seven-product-v1`, with the newest official Boss95 program
still present unchanged. Twelve paired native/7hero cases pass86 sample
comparisons. They cover16C child generation,16F actual layer2 movement,16E
door loading and all five ordinary-Up branches, plus idle16D/172/1CC state.
Room16E sprite placements match with reordered allocation slots. Trial clears,
1CC interaction,172's real exit and complete courses remain open. This updates
current-candidate coverage; it does not promote the rejected r15 or r14.

## Product integration update (2026-10-29)

The independent target described below was not present in product r14: its95
record was still a placeholder. The [r15 checkpoint](native-lowmirror-restoration.md)
now integrates the newest official Boss Demo program through
`config/native-content/sprite95-boss-module.json`. Its complete protected block
and record are byte-identical to7hero, which supplies the current behavior replay.
Four fresh r15 room16B samples match the selected95 actor; the r14 control lacks
it. Other actors and the other six rooms are not accepted by those samples.
The older pilot captures below retain their original identities and are not
relabelled as current-product evidence.

R15 is subsequently rejected for an actual C0 loading crash. The95 component
checks remain valid; accepted product r14 still lacks this record.

## Result

The new official donor `7hero` holds a type-1 record for custom sprite slot
`95`. The recipient places that slot in seven rooms but holds the type-0
placeholder record. This document records the review of the record, the
protected program, the dispatch table and one built target. The target now
carries the record and runs the donor program from the free bank `A3`. The
entry of six rooms matches the donor in the slot `95` rows. A course pass and a
clear stay open.

## Record

| Item | Value |
| --- | --- |
| Slot | `95` |
| Donor record | `013600003f0399641ae42039e5200000` |
| Init | `20: E41A` |
| Main | `20: E539` |
| Rooms | `16B`, `16C`, `16D`, `16E`, `16F`, `172`, `1CC` |
| Recipient record | `0000ffffffffffff218001218001ffff` |

The donor program lives in one protected block. The block starts at `20:E40B`, is
5,144 bytes long and has SHA-256
`20980e341c2877b32e286cb7053450ffcb54f1ee74f55f79f7a0b0b1236a6454`.

## Program review

The audit holds 52 local entry states and 2,086 instruction variants. It finds
17 outside calls, no source-bank long call and no unreviewed indirect jump.

The program dispatches through one inline table at `20:E541`. The table holds
17 entries of the form `20 lo hi`. Each entry is a JSR to a target inside the
block. The table SHA-256 is
`a4e01ed44f0046775283803db8e2b90d1794eca05c7069978cf7fd1f0094b73c`. The
dispatcher at `20:E587` holds `6c 00 00`, which is `JMP ($0000)`.

The dispatcher reads a state word at `$1504`, scales it by three and loads the
entry address from the table into `$00` and `$01`. It then jumps through
`$0000`. The table therefore must carry the same relocatable targets as the
program.

The outside calls are `00F5B7`, `01801A`, `018022`, `01802A`, `0187A7`,
`019138`, `01A7DC`, `01ACF9`, `01B44F`, `01B7B3`, `02A9DE`, `07F7D2`,
`27FB02`, `28FCC0` and `2E8DF0`. Fourteen of them are byte-identical in the
recipient. Call `0187A7` is the SpriteTool constructor hook, which points to
`10:B059` in the donor and to `31:8177` in the recipient. The call therefore
enters the recipient constructor, which is the intended target.

## Planned mapping

The plan maps the block to the free bank `A3` at `A3:E40B`. The plan then
changes the record init and main fields to `A3:E41A` and `A3:E539`. The
adapted record is `013600003f0399641ae4a339e5a30000`, and the install site is
file offset `1608642` in the recipient.

The plan keeps the variable name `BM_SEVEN_CODE_PACK` for the pack loader.

## Built target

The target is `demo11-native-sprite95`. Its recipe is
`config/native-content/sprite95-module.json` and its config is
`config/restorations/demo11-native-sprite95.json`. The identity line is
`tools/native_sprite_gap.py`.

| Item | Value |
| --- | --- |
| Target ROM | `1c88ac1188b5fb5eeb543931c09c51cb14f58b3340a6fd83a333e8aa682e0710` |
| Native binary | `9cb14175f313fbdbaca46d9449f85a5dde410c83ee4869d2a3f9a2152cd22aa2` |
| Install site | file offset `1608642` |
| Installed record | `013600003f0399641ae4a339e5a30000` |

The target mounts three packs. The pack variables keep the names
`BM_SEVEN_CODE_PACK`, `BM_NATIVE_SPRITE_PACK` and
`BM_NATIVE_GRAPHICS_PACK`.

## Entry result

The capture `sprite95-16b-matched-native-v1` uses the donor fixture
`type3-room16b-7hero.script`. The donor capture `type3-room16b-7hero-v1`
uses the same fixture.

| Slot | Sprite | Custom | X |
| ---: | ---: | ---: | ---: |
| 6 | `36` | `8C` | 304 |
| 7 | `33` | none | 144 |
| 8 | `33` | none | 112 |
| 9 | `36` | `95` | 16 |

Both hosts have the same four rows. The matched native entry replay reports
`bank=A3 resolutions=88439 executed_page_instructions=14516`.

## Six-room entry table

The table holds the slot `95` actors at the first sample. Each row lists
`(slot, sprite, custom, x)`.

| Room | Donor | Target | Rows equal |
| --- | --- | --- | --- |
| `16B` | `(9,36,95,16)` | `(9,36,95,16)` | yes |
| `16C` | `(8,36,95,175)`, `(9,36,95,112)` | `(8,36,95,172)`, `(9,36,95,112)` | no, 3 px |
| `16D` | `(8,36,95,80)`, `(9,36,95,16)` | `(8,36,95,80)`, `(9,36,95,16)` | yes |
| `16F` | `(9,36,95,16)` | `(9,36,95,16)` | yes |
| `172` | `(6,36,95,192)`, `(7,36,95,64)` | `(6,36,95,192)`, `(7,36,95,64)` | yes |
| `1CC` | `(9,36,95,48)` | `(9,36,95,48)` | yes |

The assisted entry scripts set the player position and trigger the pipe
action. The separate `16C` run samples the moving actor in slot 8 every
two frames, from `f152` through `f198`. Both hosts start in mode `0x13`
at X 191. Native reaches mode `0x14` six frames before the donor.

| Observation | 7hero | Native |
| --- | ---: | ---: |
| First sampled mode `0x14` | `f168` | `f162` |
| First sampled move to X 190 | `f170` | `f164` |
| X at `f198` | 176 | 173 |
| X in the separate entry run at `r1` | 175 | 172 |

Each host supplies all 24 samples. The actor moves one pixel left per
two frames after the first active sample. The six-frame offset accounts
for three pixels at `f198`. The entry run samples `r1` two frames later
in its script, at frame 4663. Its positions match the next step on both
trajectories.

Two rooms hold differences in other custom slots. Room `16D` places custom
`34`, whose recipient record points at a different program from the `7hero`
record. Room `172` places standard sprite `00`, whose X differs by five pixels
at the first sample. The review does not cover those slots.

## Walk result

The capture pair `sprite95-16b-walk-donor-v1` and
`sprite95-16b-walk-native-v1` uses one fixture with the entry position poke.

| Sample | Mode | Room | Player X |
| ---: | ---: | ---: | ---: |
| `w0` | `0x14` | `16B` | 16 |
| `w1` | `0x14` | `16B` | 94 |
| `w2` | `0x0B` | `16B` | 94 |
| `w3` to `w8` | `0x0E` | `16B` | 13 |

Both hosts hold the same triple at all nine samples. The historical report's
summary mentions X 94 at the drop. Its recorded states show X 94 at `w2`
and X 13 by `w3`, the first sample in mode `0x0E`. An earlier pair of
captures reported that the donor reached room `0x16E`. That fixture omitted the
entry position poke, so the two hosts entered different room states. With the
identical fixture the walk behavior matches.

## Replay verification

Use the installed `demo11-native-sprite95` build, the official `7hero`
donor and Snes9x with `snes9x_echo_buffer_hack=enabled`. The first command
needs a fresh directory. The second verifies it without running the hosts.

```sh
python3 tools/replay_sprite95.py local/sprite95-replay
python3 tools/replay_sprite95.py --check local/sprite95-replay
```

The six entries, walk and fine trajectory produce 16 captures. The test
in `tests/test_sprite_gap_target.py` verifies the hosts, packs, scripts,
dump times, completion logs and WRAM before recomputing the report.
It compares the result with the saved replay and, when present, the
historical report. A missing replay directory skips this test. A missing
sample in an existing replay fails it. These checks cover assisted
fixtures only. They do not qualify an unassisted clear or the r52 build.

## Historical reports

```
python3 tools/prepare_sprite_module.py
python3 -m unittest tests.test_sprite_module -v
```

The recipe is `config/native-content/sprite95-module.json`. The donor manifest
is `config/7hero-donor.json`. The module receipt is
`local/native-modules/sprite95-v1/preparation-receipt.json`, SHA-256
`2453be33f3d128707e71b79ae416bde4cdb362deea57ed73425e49377dbdb486`. See
`tests/test_sprite_module.py` for the module checks.

At `91d9b8a`, `tools/qualify_sprite_gap.py` produced the report
`local/reports/native-sprite95-final.json`, SHA-256
`b58379ae20656d73849488f1d13a94b29426ff31fba95728af0582585f8e1e01`. The tool
checks the ROM and binary identities, the installed record, the module receipt,
the six-room slot `95` rows and the nine walk states.

Commit `819f144` added the room `16C` load-phase analysis. The report with
that analysis has SHA-256
`5e235f539c17eee7fc3837b728655f27c6770cfbbb1321fe17ece92c32da2f61`.
On 2026-12-22 both versions reproduced their respective hashes from the
same recovered samples.

```
python3 tools/m1.py --target demo11-native-sprite95 scaffold
python3 tools/m1.py --target demo11-native-sprite95 generate
python3 tools/m1.py --target demo11-native-sprite95 build
python3 tools/m1.py --target demo11-native-sprite95 native --script recomp/inputs/type3-room16b-7hero.script --capture sprite95-16b-matched-native-v1
python3 tools/qualify_sprite_gap.py
```
