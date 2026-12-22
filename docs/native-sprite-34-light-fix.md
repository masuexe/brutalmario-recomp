# Sprite 34 in room 16A

The player accepted the r25 light circle, terrain response and frame rate
on 2026-11-05. The player also confirmed that rooms `15E` and `16D` behave
as expected without the circle. The program selects other states there.

## Why the earlier results differ

Both r24 and r25 descend directly from r22. The old r24 report calls the
moving platform a circle. Its measured state was `0C`. The accepted circle
requires the `boss` program's room-specific state `0E` and HDMA window.

| Target | Room 16A at capture tag `r2` | Cause |
| --- | --- | --- |
| r22 | State `00`, position `(16,1664)` | r20 replaced a placeholder with the `cheap-demo` program. The room list omits `16A`, so initialization returns at `3E:EC06`. |
| r24, superseded | State `0C`, position `(153,1707)` | Changing `6B` to `EA` at file offset `0x1F6C06` falls through to the platform branch. This also changed room `16D` and would affect other unmatched placements. |
| r25, accepted | State `0E`, timer `01`, position `(27,1680)` | Six pointer bytes in the slot record select the `boss` program in bank `80`. |

Room `167` retained state `0C`, position `(106,274)` and the same frame
across all three checks. The frame SHA-256 is
`d4531187ca20b70c100cfc3d0d91189456aaf7e85a6e6143c3a7846a90096d1d`.

## Accepted program

The [module recipe](../config/native-content/sprite34-boss-module.json)
maps 5,645 bytes from `20:CDFE` to `80:CDFE`. Use the native record and
address fields for the mapping. The patch's old role text still mentions
an abandoned bank CB experiment that changed the room `167` frame.

- The program has SHA-256
  `8e3ee73d44ee6a0b231d712a00b26c59bd8d52b5c4a4ceb30435f6d279a3b153`.
- The record at file offset `0x1885B2` is `013600003f8319640dce807ccf800000`.
- The program covers `0EA` through `0EE`, `108`, `152`, `153`, `15E`, `167`,
  `169`, `16A` and `16D`. The additional placement in `192` has an unusual
  `FF 30 FF 60` header and is treated as unused.

In the failed bank C0 trial the LoROM mirror interfered with pack reads.
The timer stayed at zero after 8,183 executed instructions and 47,434
resolutions. The bank 80 trial reached 610,928 instructions and 3,967,482
resolutions. Channels 4 and 5 feed the window from `7F:DF00` and `7F:E100`.
The object attribute table stayed the same while the window changed.

| Register | r22 | r25 |
| --- | --- | --- |
| `hdmaen` | `00` | `30` |
| `window` | `0, 255, 0, 0` | `15, 39, 0, 0` |
| `windowsel` | `0` | `3` |

## Evidence and limits

| Comparison | Checker | Historical report under `local/reports/` |
| --- | --- | --- |
| r24 against r22 | [Platform experiment](../tools/qualify_product_sprite_34.py) | `product-r24-sprite-34.json` |
| r25 against r22 | [Accepted module](../tools/qualify_product_sprite_34_light.py) | `product-r25-sprite-34-light.json` |

The reports record sprite state and frame hashes. Player acceptance covers
the terrain response. To repeat the checks, restore the original captures
and use a fresh `--output` path. The r52 recipe still selects this module,
and its record and `sprite34-code.bin` match r25. That comparison covers
static content only. The [forced room probe](native-boss-room-probes.md)
does not demonstrate an unassisted clear.
