# Demo 1-1 music and graphics checkpoints

These records cover the 2026-10-26 candidate builds. Music changes resolved
entry stalls. Graphics changes repaired visual assets. Each result applies
to its named build and fixture. See the [course survey](demo11-course-survey.md)
for the comparison and the [promotion record](demo11-head-promotion.md) for
the selected baseline.

The checks cover entry and short gameplay. Full traversal, completion,
saves and audible matches remain outside these checks. Open issues below
refer to the end of each batch.

[AB](#batches-a-and-b) · [CD](#batches-c-and-d) · [EF](#batches-e-and-f) ·
[G](#batch-g) · [HI](#batches-h-and-i) · [J–M](#batches-j-through-m) ·
[N–O](#batches-n-and-o) · [P](#batch-p)

## Batches A and B

### Music batch A

The legacy cheap-demo groups map to song ids with the validated formula:

```
song_id = 0x20 + 4 * group_index + slot
```

Group index counts the 16 real groups in address order from `$29:8008`.
`tools/derive_legacy_song.py` derives each song from its group.

| Song | Group | Payload |
| --- | --- | ---: |
| `21` | `$29:8008` slot 1 | 2486 |
| `2C` | `$29:E008` slot 0 | 838 |
| `44` | `$3F:A008` slot 0 | 833 |
| `45` | `$3F:A008` slot 1 | 1804 |
| `4C` | `$3F:E008` slot 0 | 679 |

The candidate installs these five payloads into their null slots. Each payload
gets a 4096-byte allocation, a RATS block and the pointer slot.

| Item | Value |
| --- | --- |
| Target | `demo11-music-batch-a` |
| Base | `demo11-star-bgm` |
| ROM SHA-256 | `07352a92bcc8a7a967b8578ca480cbaaa0b31c1ee7b87020046f52e0faa711fd` |

### Fix batch B

The candidate descends from music batch A and ports nine extended graphics IDs
from 7hero. Rooms `0x01E` and `0x114` select these IDs and the base leaves
every pointer null.

| Item | Value |
| --- | --- |
| Target | `demo11-fix-batch-b` |
| Base | `demo11-music-batch-a` |
| ROM SHA-256 | `04897aaf847d9fb3d0148974ad6702587495ccca14a22348dac5eaebc26396c6` |
| Native binary SHA-256 | `87559c6b49e8fedb6c0fd9dd8bf54ead583e11e4b20a18feb47da37f5c644709` |
| Allocation | file offset `0x1CA710`, 21232 bytes |
| Assets | `1A1`, `19A`, `19B`, `1A2`, `14B`, `14C`, `14D`, `14E`, `150` |

### Verification

`tools/qualify_demo11_music_batch.py` checks both recipe identities, the
derived payload hashes, the installed RATS blocks, the pointer slots, the
donor graphics and the captures.

| Translevel | Head | Music batch A | Fix batch B |
| --- | --- | --- | --- |
| `01E` | stall `12` | gameplay `14` | gameplay `14` |
| `043` | stall `12` | gameplay `14` | gameplay `14` |
| `038` | stall `12` | gameplay then map `0E` | gameplay `14` |

The reference and native captures match on mode, room, lives and translevel at
entry 240 and 600. Positions can drift by a few pixels because the scripts
have no controller input.

The suite now reports **36/36**.

Many other stalls need more songs or graphics. Song ids below 0x20 have no
  source yet.

## Batches C and D

### Music batch C

The candidate descends from fix batch B and installs the remaining cheap-demo
songs of the `$44:A008` group. Song `54` is already present from the Star
World work.

| Song | Group slot | Payload |
| --- | --- | ---: |
| `55` | `$44:A008` slot 1 | 1995 |
| `56` | `$44:A008` slot 2 | 3626 |
| `57` | `$44:A008` slot 3 | 3934 |

| Item | Value |
| --- | --- |
| Target | `demo11-music-batch-c` |
| Base | `demo11-fix-batch-b` |
| ROM SHA-256 | `39113adc2083ead993011db37e1e66d57bfcf400f126ecf6a50f255f2ec9505a` |

### Fix batch D

The candidate adds five extended graphics IDs from 7hero. Rooms `0x00E`,
`0x01F` and `0x149` select them.

| ID | Compressed size |
| --- | ---: |
| `11C` | 2428 |
| `1A7` | 2931 |
| `203` | 2681 |
| `204` | 2091 |
| `205` | 2856 |

| Item | Value |
| --- | --- |
| Target | `demo11-fix-batch-d` |
| Base | `demo11-music-batch-c` |
| ROM SHA-256 | `f7f88f3b3819672545d52df31788d241d05c7a260bbd61800288f65ec1a92401` |
| Native binary SHA-256 | `23854e24ab4341182507c0f625c755c5169a8caa6f7f6d0a234320e71517300c` |
| Allocation | file offset `0x1D4328`, 13155 bytes |

### Verification

`tools/qualify_demo11_music_batch_cd.py` checks both recipe identities, the
derived payloads, the RATS blocks, the graphics data, the reference captures and
the native captures.

| Translevel | Head | Music batch C | Fix batch D |
| --- | --- | --- | --- |
| `04B` | stall `12` | gameplay `14` | gameplay `14` |
| `0A5` | stall `12` | gameplay `14` | gameplay `14` |
| `00E` | stall `12` | - | gameplay `14` |
| `01F` | stall `12` | - | gameplay `14` |
| `06D` | stall `12` | - | gameplay `14` |
| `001` | stall `12` | gameplay then map | gameplay then map |

Translevel `001` has no controller input in the script, so the player falls
and the level reloads. That is not a regression.

The reference and native captures match on mode, room, lives and translevel.

The suite now reports **37/37**.

### Limits

- Songs `3C`, `3F`, `46`, `47`, `53` and `5B` still fail the
  derivation. Low ids `02`, `03`, `05`, `06` and `1A` have no source
  yet.
- About 45 further null extended graphics IDs need batches.

## Batches E and F

### Fix batch E

The candidate descends from fix batch D and ports ten extended graphics IDs
from 7hero for rooms `0x15C` and `0x15D`.

| ID | Compressed size |
| --- | ---: |
| `24B` | 2240 |
| `24A` | 3155 |
| `173` | 1763 |
| `245` | 2318 |
| `236` | 1288 |
| `248` | 1895 |
| `249` | 2202 |
| `24D` | 1579 |
| `24C` | 2510 |
| `24F` | 1966 |

| Item | Value |
| --- | --- |
| Target | `demo11-fix-batch-e` |
| Base | `demo11-fix-batch-d` |
| ROM SHA-256 | `15a4b70f8ef6666a932cf022fd8ac9ac4d7c2350fadab1def9650e7018845c53` |
| Allocation | file offset `0x1F2888`, 21252 bytes |

### Fix batch F

The candidate descends from fix batch E and ports six extended graphics IDs
from 7hero for room `0x144`.

| ID | Compressed size |
| --- | ---: |
| `131` | 3578 |
| `132` | 3601 |
| `133` | 2531 |
| `134` | 2674 |
| `135` | 2460 |
| `136` | 2343 |

| Item | Value |
| --- | --- |
| Target | `demo11-fix-batch-f` |
| Base | `demo11-fix-batch-e` |
| ROM SHA-256 | `f656e5e7bce6313db1ae9c44d7f3d9f19c1213b325ff10079f0f858bd5823c2b` |
| Native binary SHA-256 | `0b122c80320abcbad9dae79f8d6db40bfb5505f43889c5aa5a8c3da15d695968` |
| Allocation | file offset `0x240000`, 17411 bytes |

### Verification

`tools/qualify_demo11_gfx_batches_ef.py` checks both recipe identities, the
donor decoded and compressed data, the RATS blocks, the pointer slots, the
reviewed captures and the native build.

| Translevel | Head | Fix batch E | Fix batch F |
| --- | --- | --- | --- |
| `080` | stall `12` | gameplay `14` | gameplay `14` |
| `081` | stall `12` | gameplay `14` | gameplay `14` |
| `068` | stall `12` | stall `12` | gameplay `14` |

The reference and native captures match on mode, room, lives and translevel at
entry 240 and 600.

The suite now reports **38/38**.

The remaining stalls still need songs (`3C`, `3F`, `46`, `47`,
  `53`, `5B`, low ids) or more graphics batches.

## Batch G

### Raw group slices

The command-graph walk in `adapt_music` rejects songs with commands outside the
reviewed subset. The legacy group layout gives a simpler path: keep the donor
source base and copy one sequence header plus the shared data area unchanged.
When the destination base equals the source base, the sequence pointers need no
relocation.

`tools/restore_star_world_1.py` now supports `raw: true` music tracks with
`raw_group_song`.

The method was validated on two known songs:

| Song | Level | Result |
| --- | --- | --- |
| `44` (slot 0) | `043` | gameplay `14` |
| `56` (slot 2) | `04B` | gameplay `14` |

### Installed songs

The candidate descends from fix batch F and installs six raw slices from
cheap-demo.

| Song | Group | Slot | Payload |
| --- | --- | --- | ---: |
| `3C` | `$2B:8008` | 0 | 6136 |
| `3F` | `$2B:8008` | 3 | 6136 |
| `46` | `$3F:A008` | 2 | 6136 |
| `47` | `$3F:A008` | 3 | 6136 |
| `53` | `$44:8008` | 3 | 6136 |
| `5B` | `$44:C008` | 3 | 6136 |

| Item | Value |
| --- | --- |
| Target | `demo11-music-batch-g` |
| Base | `demo11-fix-batch-f` |
| ROM SHA-256 | `04d91e3d206c2b68b34fd9bfaedd402eb0dec74012775d67f9899494d65ca368` |
| Native binary SHA-256 | `aeef124577861ed222ae593efb32195acbd05348fe71b0279fa4686746d37ba2` |

Each song uses an 8192-byte allocation because the raw payload is 6136 bytes.

### Verification

`tools/qualify_demo11_music_batch_g.py` checks the identities, each raw payload
reconstruction, the RATS blocks, the pointer slots, the captures and the native
build.

| Translevel | Head | Batch G |
| --- | --- | --- |
| `02B` | stall `12` | gameplay `14` |
| `02F` | stall `12` | gameplay `14` |
| `06C` | stall `12` | gameplay `14` |

The reference and native captures match on mode, room, lives and translevel.

The suite now reports **39/39**.

### Limits

- The raw form keeps the donor data area, including unused bytes from the other
  three songs in the group. That is harmless for playback.
- The recipient plays the sequence for the installed slot. An audible match is
  not claimed.
- Low ids `02`, `03`, `05`, `06` and `1A` are not in the legacy groups.

## Batches H and I

### Fix batch H

The candidate descends from music batch G and ports ten extended graphics IDs
from 7hero.

| ID | Room |
| --- | --- |
| `10C` | `0x18` |
| `1C9` | `0x1B` |
| `1A5` | `0x103` |
| `209` | `0x116` |
| `15B` | `0x11C` |
| `228`, `229`, `22A`, `22B`, `22C` | `0x12D` |

| Item | Value |
| --- | --- |
| Target | `demo11-fix-batch-h` |
| Base | `demo11-music-batch-g` |
| ROM SHA-256 | `a2d9e2c9f60a60e97bc5acc2a525d78224fcf42987d9688246f522445361a679` |
| Allocation | file offset `0x2A8000`, 19616 bytes |

### Fix batch I

The candidate adds six extended graphics IDs from 7hero for room `0x142`.

| ID | Room |
| --- | --- |
| `106`, `112`, `116`, `11B`, `139`, `13A` | `0x142` |

| Item | Value |
| --- | --- |
| Target | `demo11-fix-batch-i` |
| Base | `demo11-fix-batch-h` |
| ROM SHA-256 | `d641b1bb174ba115480957e911ef9617e32cd9c5f6510e8b2ec1577aaa4f820f` |
| Native binary SHA-256 | `b4e1c6471dbc026efb7e8d598d85d953c2a57d044632dc5e7c0498dc6a517844` |
| Allocation | file offset `0x248000`, 16157 bytes |

### Verification

`tools/qualify_demo11_gfx_batches_hi.py` checks both recipe identities, the
donor data, the RATS blocks, the pointer slots, the captures and the native
build.

| Translevel | Head | Batch H / I |
| --- | --- | --- |
| `027` | stall `12` | gameplay `14` |
| `03A` | stall `12` | gameplay `14` |
| `040` | stall `12` | gameplay `14` |
| `051` | stall `12` | gameplay `14` |
| `066` | stall `12` | gameplay `14` |
| `018` | stall `12` | gameplay then death `0D` |
| `01B` | stall `12` | gameplay then death `0C` |

`018` and `01B` reach gameplay and then die because the scripts have no
controller input. The reference and native captures match on mode, room, lives
and translevel.

The suite now reports **40/40**.

The three unsupported songs and the low ids are still open.

## Batches J through M

### Music batch J

Raw group slices from cheap-demo, on top of fix batch I.

| Song | Group |
| --- | --- |
| `36` | `$2A:A008` slot 2 |
| `3B` | `$2A:E008` slot 3 |
| `3E` | `$2B:8008` slot 2 |
| `42` | `$3F:8008` slot 2 |
| `43` | `$3F:8008` slot 3 |

| Item | Value |
| --- | --- |
| Target | `demo11-music-batch-j` |
| Base | `demo11-fix-batch-i` |
| ROM SHA-256 | `60422232d4c9125a5426e4e7c34b6739dc0a1e9a6fbb6d88ef56a8dbae101dd9` |

### Graphics batches

All graphics come from 7hero.

| Batch | IDs | Rooms | Size | ROM |
| --- | --- | --- | ---: | --- |
| K1 | `261`, `260`, `262`, `1E8`, `1B6`, `120`, `1A4` | `0x0D`, `0x108`, `0x131`, `0x13E` | 18374 | `dee49001788fbf4c55b7bc7dbba9eb5f2405e4095079a6784af4ab94a0c78b11` |
| K2 | `22D`, `230`, `22F` | `0x110` | 7766 | `510fed8a8d9236787fcefcb6102f869675dcb19214f0f0a19416e024016d368d` |
| L | `1B1`, `1AD`, `1BE`, `222`, `223`, `103` | `0x1A`, `0x118`, `0x124`, `0x12A` | 13611 | `7abd2d3ac5c245531116409c764f60e93dac75dc526e57b49a6df258bda771a8` |
| M | `23E`, `23D`, `23F`, `23B`, `240` | `0x14B`, `0x14C` | 14436 | `f4e81c34e3d93a4bdb0123e0411cd99ba9107cedf9c3897c1e4533b5fad93f6c` |

Fix batch M native binary SHA-256:
`92cc42fc1c3309fc2cfb2895abafd7cae1703f462cc14552214945f7b667a7a5`.

### Verification

`tools/qualify_demo11_batches_jklm.py` checks the chain identities, the raw
music payloads, the graphics data, the captures and the native build.

| Translevel | Base | Fix batch M |
| --- | --- | --- |
| `00D` | stall `12` | gameplay `14` |
| `01A` | stall `12` | gameplay `14` |
| `02C` | stall `12` | gameplay `14` |
| `034` | stall `12` | gameplay `14` |
| `03C` | stall `12` | gameplay `14` |
| `048` | stall `12` | gameplay `14` |
| `04E` | stall `12` | gameplay `14` |
| `055` | return to map `0E` | gameplay `14` |
| `056` | stall `12` | gameplay `14` |
| `062` | stall `12` | gameplay `14` |
| `06F` | stall `12` | gameplay `14` |
| `070` | stall `12` | gameplay `14` |

All twelve stay in gameplay at entry 240 and 600. The reference and native
captures match on mode, room, lives and translevel.

The suite now reports **41/41**.

### Causality check

Music batch J alone unblocks all twelve levels. Reference captures of the music
batch J candidate reach gameplay at entry 240 for every one of them:
`00D`, `01A`, `02C`, `034`, `03C`, `048`, `04E`, `055`, `056`,
`062`, `06F` and `070`.

The graphics batches K1, K2, L and M update the graphics of those rooms. They
are not required for entry. This is an important scope correction: the music
batches fix the stalls; the graphics batches are visual work.

Captures: `local/captures/d11-musiconly-*`.

The graphics edits are visual only. An audible or visual comparison against
  the original is not claimed.

## Batches N and O

This note records the resolution of the low-id music blocker
and the last chain batches.

### Finding: built-in playback for the low ids

Two probe candidates installed different real song payloads into slot `02` on
the chain end. The reference captures of translevel `09E` produced
byte-identical `audio.wav` files (same SHA-256,
`61484761c7ea3620f588b055803eb64337cebe22f4e53fbec2c02995a0f514a1`).

The same test at slot `6D` on translevel `0A6` also produced identical audio.

Conclusion: for ids `02`, `03`, `05`, `06`, `1A` and `6D` the engine
plays its own built-in song and ignores the uploaded payload content. The null
table slot only stops the upload handshake, which in turn stalls Mario Start.
A valid payload satisfies the handshake, and the correct built-in song plays.

This is not a wrong-song placeholder. The music is the engine's own track.

Probe captures: `local/captures/probe-slot02-a`, `probe-slot02-b`,
`probe-slot6d-a`, `probe-slot6d-b`.

### Music batch N

The candidate descends from fix batch M and fills the six low slots with valid
raw slices of a reviewed donor group.

| Item | Value |
| --- | --- |
| Target | `demo11-music-batch-n` |
| Base | `demo11-fix-batch-m` |
| ROM SHA-256 | `9d5855cfa1df296730e2a3afb9fd2647ef45ab4d028e2a3407e6efe55efaaa24` |
| Slots | `02`, `03`, `05`, `06`, `1A`, `6D` |

### Graphics batches O1 and O2

| Batch | IDs | Rooms | ROM |
| --- | --- | --- | --- |
| O1 | `30F`, `30E`, `130`, `21E`, `21F`, `164` | `0x122`, `0x139`, `0x154` | `e5e3376f590d0a256cd25de94b102c2b11bee883be41f37b2ce1b61d3d7780bf` |
| O2 | `287`, `286`, `288`, `1AB`, `202`, `201`, `289` | `0x173` | `8bd3a8d440ea0cffff17003e85f2657af6788a1d7169cdbd8e4b0277957fc0cc` |

Fix batch O2 native binary SHA-256:
`63676019696575cf29144298f183d2ab43ce09e581892c877d22d4dca0d1f391`.

### Result

All 39 remaining chain stalls now reach gameplay at entry 240 (mode `14`):

| Result at entry 600 | Count |
| --- | ---: |
| Playable `14` | 35 |
| Death from no input (`0E`/`0B`) | 4 |

The four levels that die are `024`, `097`, `0AD` and `0BE`. Their lives
drop from 4 to 3 at the transition, so the scripts fall into a pit. This is the
same no-input behavior already recorded for `001`, `018` and `01B`.

`tools/qualify_demo11_batches_no.py` checks the chain identities, the music
and graphics installation, all 39 reference captures and eight native captures.

The suite now reports **42/42**.

### Causality check

Music batch N alone unblocks all four low-id levels that also needed graphics.
Reference captures of the music batch N candidate reach gameplay at entry 240
for `046`, `05D`, `078` and `097`.

The graphics batches O1 and O2 update the graphics of those rooms. They are not
required for entry.

Captures: `local/captures/d11-musiconly-*`.

The built-in songs are the engine tracks. An audible comparison against the
  legacy donor was not possible.

## Batch P

This batch closes the graphics references of the restored
content. It is the final candidate chain end.

### Content

| Item | Value |
| --- | --- |
| Target | `demo11-fix-batch-p` |
| Base | `demo11-fix-batch-o2` |
| Donor | 7hero |
| ROM SHA-256 | `48891cf75b570e4118f8646f7f216d50505d047edc40341b3d0dccdc8cc3022c` |
| Native binary SHA-256 | `d8879d7e5d41692d40f1a08b501fad7156469916142d78a62a8817924113a6cb` |

| Graphics ID | Room | Size |
| --- | --- | ---: |
| `226` | `0x129` (translevel `04D`) | 2394 |
| `1AC` | `0x130` (translevel `054`) | 1655 |

### Result

| Translevel | Entry 240 | Entry 600 |
| --- | --- | --- |
| `04D` | gameplay `14` | no-input death |
| `054` | gameplay `14` | gameplay `14` |

Reference and native captures match on mode, room, lives and translevel.

### Graphics references

- Base Demo 1-1 has 190 unique empty extended graphics slots.
- After batch P the chain end has 88 unique empty slots in 53 rooms.
- No room that stalled on the head has an empty slot anymore.
- The 53 remaining rooms are original Demo 1-1 content. Empty slots are normal
  in this game, and the engine uses fallback graphics.

### Verification

`tools/qualify_demo11_batch_p.py` checks the chain identity, the graphics
data, the captures, the native build and the empty-slot property. The suite
reports **44/44**.

The whole-line audit for batch P passes: 40 recipes reproduced, 386,151
changed bytes inside 495,263 reviewed bytes, zero unexpected bytes.
