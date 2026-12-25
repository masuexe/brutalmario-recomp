# Static custom sprite health check and Product R53 (`sprite7f` fix)

Date: 2026-12-25.

## Scope

A two-layer static health check audited all 256 custom sprite slots in
`demo11-native-product-r52` (ROM plus all 68 mounted packs) against all nine
supplied official chronology ROMs (`demo6 -> demo7 -> cheap-demo -> ow -> mazo
-> 7hero -> boss -> demo-only-1 -> demo-1-1`), followed by a full 65816
control-flow and risk scan across all 172 active custom sprites (including the
8 sprites using `JSL $0086DF` `ExecutePtr` inline pointer tables).

## Key static results on r52

- **Pack layout**: all 68 packs have zero LoROM backing-buffer overlaps; all 59
  executable packs sit in low-mirror safe banks (`$80..$BF`, none in `$C0..$FF`).
- **Crash opcodes and jumps**: 0 reachable `BRK`/`COP`/`STP`/`WDM` opcodes, 0
  unpatched donor-bank `JSL`/`JML` calls, and 0 broken static dynamic child
  spawns across 79 spawning sprites.
- **Placeholder slots**: the 7 placed placeholder slots (`96`, `A5`, `A6`, `E8`,
  `E9`, `EA`, `F5`) are placeholders in every supplied official ROM.
- **Confirmed real bug (`Slot 7F`, room `0A5`)**: fixed in `r53` below.

## Confirmed bug fixed in `demo11-native-product-r53`

### Root cause in `sprite7f-module.json` (r3 through r52)

In `cheap-demo`, `Slot 7F` (`24:A2F1`, 1,513 bytes) contains SMW's `ChangeMap16`
helper at `24:A7AC`, called from 24 sites inside room `0A5`. At `24:A7AF..A7B3`,
the routine executes `PHB; LDA #$00; PHA; PLB` (`8B A9 00 48 AB`), explicitly
setting Data Bank to `$00` so that `24:A7EF` (`LDA $BEA8,X`) and `24:A7F4`
(`LDA $BEA9,X`) read SMW's bank-00 Layer 1/2 pointer table (`$00:BEA8` =
`a8 bd e8 bd 28 be 68 be`, identical in `cheap-demo` and `r52`).

The historical recipe `config/native-content/sprite7f-module.json` misclassified
those two instructions as bank-local reads of `$24:BEA8`, appended 128 unrelated
bytes from `$24:BEA8` at `$B4:A8DA`, and patched the two instructions with
byte-swapped little-endian operands:

- `24:A7EF`: `BD A8 BE` (`LDA $BEA8,X`) → `BD A8 DA` (`LDA $DAA8,X`)
- `24:A7F4`: `BD A9 BE` (`LDA $BEA9,X`) → `BD A8 DB` (`LDA $DBA8,X`)

With `DB = $00`, every `ChangeMap16` call read unrelated bank-00 bytes at
`$00:DAA8`/`$00:DBA8` instead of `$00:BEA8`/`$00:BEA9`.

### Live reproduction before fix (assisted room `0A5` entry)

Using an assisted room `0A5` transfer fixture (`map16_04BA` counts Map16 tile
`0x04BA` in WRAM `$7E:C800..$7E:FFFF` / `$7F:C800..$7F:FFFF`, matching the
`LDA #$04BA` tile value written by `B4:A787`):

| Sample | `cheap-demo` (Snes9x donor) | `r52` (broken `sprite7f-code.bin`) | `r53` (fixed `sprite7f-code.bin`) |
| --- | ---: | ---: | ---: |
| `entered` | 6 | 6 | 6 |
| `f120` | 10 | 6 | 10 |
| `f240` | 14 | 6 | 14 |

### Fix in `r53`

- New recipe: `config/native-content/sprite7f-map16-fix-module.json`
  (preserving historical `config/native-content/sprite7f-module.json` intact for
  historical recipes `r3..r52` and `demo11-native-sprite-full`).
- Restores the unmodified 1,513-byte `cheap-demo` block (`7e39a5ed...`) in
  bank `B4`, removes the unused 128-byte `$24:BEA8` appendix, pins `$00:BEA8`
  (8 bytes) across donor and base in `shared_dependencies`, and documents
  `24:A7EF`/`24:A7F4` in `ignored_operands`.
- Product recipe: `config/restorations/demo11-native-product-r53.json`
  (replaces manifest index 34 in place; ROM SHA-256 unchanged from `r51`/`r52`).
- Active regression test: `tests/test_product_r53_sprite7f.py` (included in
  `tests/active_suite.py`).

## Plan A items verified clean (no fix needed)

- **Slots `58` and `78`** (`cheap-demo` vs `demo-only-1`): normalized opcode
  comparison confirms the only difference is factoring inline `GET_DRAW_INFO`
  into `JSL $28FD6D` (which is byte-identical in `r52`/`r53`).
- **Slots `09`, `35`, `9A`**: constant-offset address relocations of the same
  ASM source.
- **Slot `A4`** (`demo-only-1` 957B vs `demo-1-1` 577B): intentional newer
  `demo-1-1` DK Coin implementation using the `$7F1820` translevel bitmask.
- **Music writes `$0D`, `$0E`, `$0C`, `$08`, `$1E`** (`F1`, `F2`, `30`, `05`,
  `6F`, and 67× `$1E` sites): `0F:C0D0..C0EC` bypasses `$0F:E000` for `$0D..$11`
  and `$1E`/`$20`/`$80`; `$0C` (`$13:94FB`, 485B) and `$08` (`music-pack.bin`,
  1,894B) are valid non-null songs.
- **`JSL $00F606`** (`38`, `3B`, `5D`, `61`, `92`, `A0`): `r52`, `boss`,
  `demo-only-1` and `demo-1-1` all share standard `KillMario` at `$00:F606`.
- **False-positive static reads**: `Slot 99` sets `DB = $07` before reading
  `$FBF3,Y`/`$FC13,Y`; `Slot 56` sets `DB = $00` before reading `$BEA8,X`/`$BEA9,X`;
  `Slot 00` calls `lang-r47-code.bin` at `$90:82DA`/`$90:82F3`.

## Deferred follow-up (non-crashing)

Ten legacy `cheap-demo`/`boss` sprites (`11`, `12`, `14`, `24`, `25`, `2C`,
`33`, `3F`, `92`, `A0`) still write legacy per-bank `$1DFB` IDs (`$21..$24`).
All four slots point to valid ARAM `$5400` songs in `r53` (no stall or crash),
but `$22..$24` hold unrelated `demo-1-1` tracks (such as Overworld themes)
rather than each boss's original per-bank track. Remapping them requires
per-boss donor audio identification and listening verification, tracked
separately from this checkpoint.
