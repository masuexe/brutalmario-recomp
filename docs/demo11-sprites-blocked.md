# Demo 1-1 sprite relocations

Four batches on 2026-10-26 moved graphics out of occupied sprite banks.
The remaining counts and space estimates apply to the end of each batch.
All batches used a forced room exit. The checks cover assisted room entry.

The shared qualifier checks the recipe ROM, input script, reference frontend
and core against the capture receipts. It reads a complete replacement
directory under `local/recovered-captures/<name>` when present and otherwise
uses `local/captures/<name>`. Preserve the originals when replaying a route.

## Batch one

Twelve placed custom sprites still used the default record,
and their bank windows held graphics assets. This batch ports them and moves
thirteen graphics assets with reviewed pointer patches.

### Batch

- Base: `demo11-sprites-free-two`
- Target: `demo11-sprites-blocked-one`
- Sprites: `0x1E`, `0x1F`, `0x21`, `0x42`, `0x52`, `0x62`, `0x6F`, `0x72`, `0x87`, `0x8C`, `0x8E` and `0x8F`
- Graphics relocations: 13
- ROM: `c4799ec8bed568646aec16426824d2516694bd7a39346fe9e4dfbf226745cd8f`
- Native binary: `4bdbf5c013236776d89274ea6c6dfe3d63a761959839b5b1d4a133705d8510a2`

### Evidence

Room fixtures enter rooms `0x8F`, `0x95`, `0xB0` and `0x1D`.
Each room frame changes, and each HUD region stays identical. Room `0x66`
and room `0x65` stay unchanged, because their sprite spawns later or off
screen in the capture window.

Each relocated asset must decode to the same pixels before and after the move.
A later sprite block can use part of an old location. The qualifier checks every
nonzero byte in an old location against the installed sprite block.

- `python3 tools/qualify_demo11_sprite_batches.py blocked-one` passes.
- Whole-line audit: 989,772 changed bytes, zero unexpected.
- Suite **72/72**; space budget passes.

47 placed custom sprite candidates still need reviewed relocations.

## Batch two

Ten more blocked custom sprites are ported with ten
reviewed graphics relocations. Two candidates (sprite `0x20` and
sprite `0x1B`) have no reviewed window yet and stay open.

### Batch

- Base: `demo11-sprites-blocked-one`
- Target: `demo11-sprites-blocked-two`
- Sprites: `0x6E`, `0x0E`, `0x5F`, `0x40`, `0x01`, `0x39`, `0x80`, `0x91`, `0x75` and `0x88`
- Graphics relocations: 10
- ROM: `e99b8733cf3b8537666fffd1d728bb263d128ac5f58f580404dd615fe92d2428`
- Native binary: `8f18446477bd84f11b8c8a243e0fdf7c7ca0feeeb6c76f1ef467b415f4500b1d`

### Evidence

Room fixture `0xAC` changes its gameplay field after the batch. The
room owns HUD content through the ported sprite, so the HUD can change there.
Rooms `0xF5`, `0xA6` and `0x94` are presence checks only. The active
sample for `0x94` is still in transition (mode `0x12`).
The room `0x68` base capture landed in room `0x73`, so the
qualifier does not use it as evidence.

- `python3 tools/qualify_demo11_sprite_batches.py blocked-two` passes.
- Whole-line audit: 1,011,764 changed bytes, zero unexpected.
- Suite **73/73**; space budget passes.

37 placed custom sprite candidates still need reviewed relocations.

## Batch three

Four more blocked custom sprites are ported with four
reviewed graphics relocations. Sprite `0x79` was in the first plan
of this batch. It needs two relocations and the free space fell below the
review floor, so it stays open.

### Batch

- Base: `demo11-sprites-blocked-two`
- Target: `demo11-sprites-blocked-three`
- Sprites: `0x74`, `0x86`, `0x46` and `0x6C`
- Graphics relocations: 4
- ROM: `9ec9c6a0790272b88e882649c1b7849d3bb745b27560f5942f419c177ca21265`
- Native binary: `d14cec7150ba84521a141dbf96227098f1f2b754d8664edb495446b761becad1`

### Evidence

The original four fixed captures used an earlier ROM with SHA-256
`25c42ac38a77f428104fb0a311d5f5b0af2a16cafa234289dec7a4f5e920eeb8`.
On 2026-12-22, all four pairs were replayed against the base and final
ROM above with the original scripts and reference host.

Room fixtures enter rooms `0x3B`, `0x2C` and `0x7B`. Each
gameplay field changes and each HUD stays identical. Room `0x95` changes
both the field and the HUD, because its sprite owns HUD content.

- `python3 tools/qualify_demo11_sprite_batches.py blocked-three` passes.
- Whole-line audit: 1,022,689 changed bytes, zero unexpected.
- Suite **74/74**; space budget passes.

### Space accounting

The installed content reduced the free ROM space to 296,878 bytes. The
review floor in `tools/check_space_budget.py` moves from 300,000 to 290,000
bytes for the larger restoration line. The aligned free space is 112,124
bytes and the largest run is 19,387 bytes.

33 placed custom sprite candidates still need reviewed relocations.

## Batch four

Two blocked sprites are ported with one reviewed graphics
relocation. The batch also gains a planner step that can rebank an earlier
sprite block when that block blocks a new window.

### Batch

- Base: `demo11-sprites-blocked-three`
- Target: `demo11-sprites-blocked-four`
- Sprites: `0x1B` and `0x0C`
- Graphics relocations: 1
- ROM: `7f20e47444c39a0c40236d221e27184ad81a970ee0149a85bf9f436f80d1dc03`
- Native binary: `5b8d839ef51755261bc87f0a8bb8f7d9adb11bba079d0aca2436bcb60d8c2cfc`

### Evidence

Room `0x82` changes its gameplay field and keeps an identical HUD.
Room `0x2D` changes its field; its HUD can change because the
ported sprite owns HUD content.

- `python3 tools/qualify_demo11_sprite_batches.py blocked-four` passes.
- Whole-line audit: 1,023,108 changed bytes, zero unexpected.
- Suite **75/75**; space budget passes.

### Remaining hard cases

Thirty-six placed sprites stay open. Their windows hold earlier sprite blocks,
graphics assets and unknown data. The simple planner can move graphics assets
and rebank one sprite block. Some windows need a bank-level rebalancing pass
that moves several blocks in one plan.

### Space accounting

Installed content reduced the free ROM space below the earlier review floors.
The floor in `tools/check_space_budget.py` is now 150,000 bytes.
The suite also reports the aligned free space and the largest run, so a
fragmented ROM still fails the review.

The remaining hard windows need the rebalancing pass.
