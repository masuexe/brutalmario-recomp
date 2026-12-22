# CC boss and lobby sprites

The 2026-10-26 captures below track the boss room and two successive lobby
repairs. Forced room exits verified entry and activation. Full traversal
and boss combat remained outside these checks. The [HP display work](demo11-hp-bars.md) records the HUD changes.

## Boss room

Rooms around the CC boss room placed custom sprites `0x63` and
`0x65` with the default record. The HP-bar recipe restored the HUD
display, but the CC room still ran no custom sprite code. This batch ports the
two cheap-demo records and code blocks.

### Batch

- Base: `demo11-hp-bars`
- Target: `demo11-sprites-cc`
- Sprites: `0x63` (1424 bytes, bank `0x3F`), `0x65` (668 bytes, bank `0x3E`)
- Both code blocks fit their reviewed windows directly; no relocation is
  needed.
- Rooms that place the IDs:
  - `0x63`: `0xCC`, `0xCF`, `0xD0`, `0xD1`
  - `0x65`: `0xCC`, `0xCF`, `0xD0`, `0xD1`, `0xD2`, `0xD5`, `0xD6`, `0xDB`

- ROM: `8d9330deea6ccd50bcbb9bbe466a7aef92f834cb45dfca5de2be10dce782bff4`
- Native binary: `e5e1a3e98804ff48b0c45daccfce4c7500b113c0bf24bb6f2f6b9b6f40058ede`

### Evidence

A CC room-exit fixture enters room `0xCC` from the level `0x15F` corridor.
Before the batch, the custom sprite numbers `0x63` and `0x65` appear once
and then stop (status 0). After the batch they stay active (status 8) and the
room frame shows the additional object next to Mario. The HP HUD region is
byte-identical between the two captures, so the HP-bar recipe is untouched.

- `python3 tools/qualify_demo11_sprite_batches.py cc` passes.
- Whole-line audit: 888,924 changed bytes, zero unexpected.
- Suite **62/62**; space budget passes.

The CC boss behaviour and the remaining CC lobby sprite gaps need user
  playtesting.

## Lobby sprite 0x69

Rooms `0xD6`, `0xDA`, `0xDB`, `0xE0`,
`0xE2` and `0x155` place custom sprite `0x69` with the
default record. The CC boss sprites `0x63` and `0x65` already use
`demo11-sprites-cc`. This batch ports sprite `0x69` from cheap-demo.

### Batch

- Base: `demo11-hp-room146`
- Target: `demo11-sprites-cc-lobby`
- Sprite: `0x69`, 1227 bytes at `$37:BA1A`
- Rooms: `0xD6`, `0xDA`, `0xDB`, `0xE0`, `0xE2`, `0x155`
- The window is free in banks `0x37` and `0x3A`. The batch uses `0x37` and
  needs no relocation.
- ROM: `34bddb8412945c68e82f78bb642d46c0c41ffa5b27e112e5d6925d62b1fd21df`
- Native binary: `9d10c89196d666c2bcf86dc2713ea1b6c857e9dd1792fb9fba9f9c26e061172e`

### Evidence

A room-exit fixture enters room `0xDA` from the level `0x15F` corridor.
Sprite `0x69` starts in status 8 in both captures. At the later sample
it stops in the base (status 0) and stays active in the port (status 8).
The room frame changes (554 pixels at entry, 1109 pixels later).
The HUD region stays identical. A yellow creature appears next to Mario.

- `python3 tools/qualify_demo11_sprite_batches.py cc-lobby` passes.
- Whole-line audit: 890,311 changed bytes, zero unexpected.
- Suite **65/65**; space budget passes.

Sprites `0x5B`, `0x67`, `0x68`, `0x6A` and `0x71` stay open.
  Their windows need reviewed relocations.

## Remaining lobby sprites

The CC lobby rooms place five more custom sprites that
still used the default record: `0x67`, `0x68`, `0x6A`, `0x71` and
`0x5B`. Their bank windows held graphics assets. This batch ports the
sprites and relocates nine graphics assets with reviewed pointer patches.

### Batch

- Base: `demo11-sprites-cc-lobby`
- Target: `demo11-sprites-cc-lobby-full`
- ROM: `3ef5817beffc26b5c11cb51d0c810839478db9bf4234a59c6cf27f9c25fdeff0`
- Native binary: `688e23563f11f963d2abfb311729cda6b5706f73c8a611a343ca261f43c5b952`

| Sprite | Rooms |
| --- | --- |
| `0x67` | `0xCD`, `0xD6`, `0xD7`, `0xD8`, `0xD9`, `0xDA`, `0xDB`, `0xDC`, `0xDD`, `0xDE`, `0xDF`, `0xE1`, `0xE5`, `0xE6`, `0xE7` |
| `0x68` | `0xD3`, `0xD4` |
| `0x6A` | `0xD8`, `0xE2`, `0xE3`, `0xE4` |
| `0x71` | `0x3A`, `0x55`, `0x99`, `0xC4` |
| `0x5B` | `0xC1` |

### Graphics relocations

Each relocation moves one graphics asset to a free bank run. The batch patches
the pointer slot and zeroes the old location. A later sprite block can use part
of an old location. The qualifier checks each nonzero byte in an old location
against the installed sprite block. Each relocated asset must decode to the
same pixels before and after the move.

### Evidence

The qualifier compares the entry frame for room `0xC1` and the later frame
for `0xD3`, `0xD8` and `0xC4`. Each selected frame changes in the gameplay
field and keeps the same HUD. In the 2026-12-22 replay, the earlier
`0xC4` frame differed by 138 HUD pixels. The HUD comparison applies only
to the later sample there. Room `0xCD` stayed in mode `0x12` and showed
no frame change. It is outside the four room checks.

- `python3 tools/qualify_demo11_sprite_batches.py cc-lobby-full` passes.
- Whole-line audit: 922,380 changed bytes, zero unexpected.
- Suite **66/66**; space budget passes.

Lobby playtesting and the sprite tile graphics gap remained open.
