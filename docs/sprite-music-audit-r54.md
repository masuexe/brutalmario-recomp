# Custom Sprite Legacy `$21..$24` Music Mapping Audit and Product R54 Fix

Date: 2026-12-25.

Following the Layer 1/2 static sprite audit (`docs/sprite-health-check-r53.md`)
and the subsequent Plan B dynamic sweep on `demo11-native-product-r53` (346
assisted live runs across 111 representative rooms covering all 157 placed
custom sprites: 0 crashes, 0 `BRK`, 0 pack rejections, 0 missing custom sprites
relative to official donors), this audit resolved the 10 legacy-family custom
sprites whose programs still wrote group-relative `$1DFB = #$21..#$24` music
commands.

## Why legacy `$1DFB = #$21..#$24` played the wrong songs

In the legacy donor family (`cheap-demo`, `boss`, `7hero`, `mazo`), custom
music is stored in four-song upload groups (`cheap-demo` at ARAM `$6800`,
`boss` via `$10:CD90..CDD8` at ARAM `$6000`). Loading any song in group
`[G, G+1, G+2, G+3]` (where `G = song_id & ~3`) uploads all four songs of that
group, and writing `$1DFB = #$21 / #$22 / #$23 / #$24` selects group slot
`0 / 1 / 2 / 3` (`G+0 / G+1 / G+2 / G+3`).

On the modern Demo 1-1 line (`demo11-native-product-r53`), `$0F:E000` uploads
individual songs directly to ARAM `$5400`, and slots `$21..$24` hold unrelated
songs (e.g. Overworld tracks `$22`–`$24` and `$21` at `34:E008`). Every legacy
sprite writing `$1DFB = #$21..#$24` therefore triggered the wrong track.

## Complete 10-sprite audit and r54 resolution

Each sprite was audited by:
1. Disassembling all `$1DFB` writes and `$010B` room-dispatch branches.
2. Tracing direct/secondary incoming exits to determine the loaded legacy
   four-song group for rooms without their own Layer 1 `40 60 <song+1>` object.
3. Matching reachable N-SPC channel streams of every legacy group slot in both
   `cheap-demo` and `boss` against all active `$0F:E000` and `music-pack.bin`
   tracks in `r53`.

| Slot | Pack (Bank) | Donor | Active Room(s) & Legacy Group | Write Site (Source) | Change | Verified Target Track | Status in `r54` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `11` | `sprite11-code.bin` (`AA`) | `cheap-demo` | `155/156/158/159` (`$50/$51`, group `$50..$53`) | `1AB4BB` (`AA:B4BB`) | `$23 -> $A3` | Legacy `$52` (`1A:C9BB`, 520B `$5400`, 80% channel match) | **Fixed** |
| `12` | `sprite12-code.bin` (`AB`) | `cheap-demo` | `15B` only (`$010B==$5B -> $1504=1`, `$50`, group `$50..$53`) | `1692C9` (`AB:92C9`) | `$23 -> $A3` | Legacy `$52` (`1A:C9BB`, 520B `$5400`, 80% channel match) | **Fixed** |
| `14` | `sprite14-code.bin` (`AD`) | `cheap-demo` | `157/15C` (`$4C`, group `$4C..$4F`) | `1D8288`, `1D85FE`, `1D8897`, `1D8B7C` (×4) | `$24 -> $4F` | Legacy `$4F` *X vs. Zero* (`music-pack.bin`, matching `sprite2d-15d-music-module`) | **Fixed** |
| `14` | `sprite14-code.bin` (`AD`) | `cheap-demo` | `157/15C` (`$4C`, group `$4C..$4F`) | `1D8769`, `1D898B`, `1D8C87` (×3) | `$21 -> $4C` | Legacy `$4C` (`37:E008`, 671B `$5400`, matches room `157/15C` BGM) | **Fixed** |
| `25` | `sprite25-code.bin` (`8F`) | `boss` | `154` via `0EF ($58) -> 0EE (-) -> 154 (-)` (group `$58..$5B`) | `20B016` (`8F:B016`) | `$21 -> $A0` | Legacy `$58` *Boss Theme* (`1D:8954`, 2668B `$5400`, 89% match) | **Fixed** |
| `25` | `sprite25-code.bin` (`8F`) | `boss` | `154` via `0EF ($58) -> 0EE (-) -> 154 (-)` (group `$58..$5B`) | `20B831` (`8F:B831`) | `$24 -> $78` | Legacy `$5B` (`15:B155`, 324B `$5400`, 72% match; same as room `12D` `5B->78`) | **Fixed** |
| `25` | `sprite25-code.bin` (`8F`) | `boss` | `154` phase 2 (group `$58..$5B` slot 2) | `20B510` (`8F:B510`) | *(unchanged `$23`)* | Legacy `$5A` (*Akuma's Theme*) is unported in Demo 1-1 / `r54` | **Deferred** |
| `2C` | `sprite2c-code.bin` (`98`) | `cheap-demo` | `05B` via direct exit from `0BC ($2D)` (group `$2C..$2F`) | `21803F` (`98:803F`) | `$24 -> $2F` | Legacy `$2F` (`33:D008`, 787B `$5400`, 69–73% match; installed by `demo11-room010-music`) | **Fixed** |
| `33` | `sprite33-code.bin` (`8E`) | `boss` | `0FE` (`$32`, group `$30..$33`) | `15AEB8` (`8E:AEB8`) | `$23 -> $AC` | Legacy `$32` *Last Battle* (`27:BC43`, 2318B `$5400`, 79% match; matches room `0FE` BGM) | **Fixed** |
| `3F` | `sprite3f-code.bin` (`BC`) | `cheap-demo` | `05D` (`$38`, group `$38..$3B`) | `22AD37` (`BC:AD37`) | `$21 -> $A4` | Legacy `$38` *The Decisive Battle* (`1E:8009`, 1645B `$5400`; matches room `05D` BGM) | **Fixed** |
| `92` | `sprite92-code.bin` (`B3`) | `cheap-demo` | `00D` only (`$1504==0 -> $DFA6 -> $E051`, `$3B`, group `$38..$3B`) | `24E057` (`B3:E057`) | `$24 -> $9C` | Legacy `$3B` *Irwin on Reflection* (`1C:F04F`, 1801B `$5400`, 66–68% match) | **Fixed** |
| `A0` | `spritea0-code.bin` (`A7`) | `cheap-demo` | `083` (`$2A`, group `$28..$2B`) | `25B5F8` (`A7:B5F8`) | `$23 -> $9F` | Legacy `$2A` (`1C:F774`, 1525B `$5400`, 69% match in `boss`; matches room `083` BGM) | **Fixed** |
| `24` | ROM bank `38` | `cheap-demo` | `079` only (`$010B==$79`, room `079` sets `$0DDA=$12 < $20`) | `38:8060` | *(unchanged `$22`)* | Ambiguous (`cheap-demo` inherits `00A` group `$30..$33` slot 1 = `$31` *Go Red Team!*, conflicting with wiki *Go! Go! Kids!* `$39`/`$98`) + ROM-resident in frozen Star World center bank `38` | **Deferred** |

## Scope and boundaries

- `demo11-native-product-r54` keeps `rom.sfc` byte-identical to `r51`–`r53`
  (`be82cf49edd22a975fbce35ac7d570260494fc7812715fd2862f497504ce5948`) and updates
  only the 9 external sprite code packs (`16` single-byte `LDA #<song>` edits).
- Static channel-stream verification and `$1DFF` selection checks confirm that
  each remapped sprite requests the intended non-null ARAM `$5400` track; this
  is not a substitute for human listening acceptance across every boss phase.
- The two deferred writes (`Slot 25` `20B510` unported legacy `$5A`, and
  ROM-resident `Slot 24` `38:8060` in unfinished Special Warp Star room `079`)
  both target valid non-null slots and do not stall the audio driver.
