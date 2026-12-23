# Mazo 9B and 9C relocation check

The historical `demo11-native-product` runs 9B at `9E:EFAE` and 9C at
`9F:8000`. Both match the standalone native A2 programs at every sampled
fight tag. The official Mazo donor has different timing. This check uses
assisted pipe actions and covers neither unassisted play nor the current r52
build.

## Native comparisons

The native fixtures override the map node, enter room `146` and force a pipe
action. Each run samples 19 tags from `fight060` to `fight600` at 30-frame
intervals, then `fight1200` and, for 9B, `fight2400`. The comparison checks
room, mode, active slot, sprite number, custom ID, position, status and
the indexed `$1504` and `$C2` bytes. Counts below come from the run logs
for the indicated bank over the complete fixture.

| Room | Program | Native targets | Bank | Resolutions | Page instructions |
| --- | --- | --- | --- | ---: | ---: |
| 190 | 9B | sprite-full | C8 | 12,627,004 | 1,787,755 |
| 190 | 9B | standalone | A2 | 17,534,396 | 2,738,710 |
| 190 | 9B | probe and product | 9E | 17,534,396 | 2,738,710 |
| 151 | 9C | sprite-full and probe | C9 | 422,392 | 66,559 |
| 151 | 9C | standalone and probe | A2 | 1,227,003 | 196,398 |
| 151 | 9C | probe and product | 9F | 1,227,003 | 196,398 |

The C8 and C9 runs retain only slot 9 and remain in gameplay at
`fight1200`. The 9E and 9F runs agree with A2 on all 21 and 20 fight
samples respectively, including the return to map mode `0E`.

- In room `190`, three persistent parts occupy slots 6, 7 and 9 at
  `fight150`. The count reaches five at `fight270` and nine at `fight450`.
  Three parts remain at `fight600`.
- In room `151`, slots 7 and 9 are active at `fight180`. Slot 6 joins
  them by `fight240`. The product reaches map mode by `fight570`.

A separate E0 probe hit an architectural `BRK` at `E0:C2A8` despite
logging a script quit. Its log shows 218 resolutions and 31 page
instructions. The replay verifier rejected this run. It has no passing
receipt and is excluded from the table.

## Direct donor comparison

The donor fixtures approach through the castle. The final pipe action and
sampling intervals match the native fixtures. The table lists every equal
fight tag using the same fields without shifting the samples. The numeric
suffix counts frames after the pipe action on each host.

| Room | Equal fight tags | First sampled difference in actor count |
| --- | --- | --- |
| 190 | 150, 600, 1200, 2400 | At 120 the donor has three actors and the product has one |
| 151 | 060, 090, 180, 1200 | At 120 the donor has two actors and the product has one |

At `fight600` in room `151` the donor is still in mode `0D`. Equal
standalone and product samples cannot establish full donor parity.

## Program identity and scope

The standalone and probe ROMs change just the selected 16-byte record in
`demo11-native-sprite9e`. The init and main bank bytes select the mount.
9B retains all 3,399 source bytes. 9C changes 72 reviewed bank operands
in its 12,412-byte program. The tests reconstruct both programs from the
official donor and compare them with each installed pack.

The [indexed state checks](native-sprite-full.md#mazo-actor-state-in-the-historical-sprite-full-build)
show why bank choice matters after `PHK/PLB`. A2, 9E and 9F preserve the
low WRAM mirror. C8 and C9 lack it. These replays do not trace an individual
bus read or establish a unique cause for the missing actors.

## Reproduction

Use the historical targets listed in `tools/replay_mazo_relocation.py`,
their matching build receipts, the official Mazo ROM and the pinned Snes9x
frontend and core. The tracked inputs are the `mazo-9b` and `mazo-9c`
donor and native fixture scripts under `recomp/inputs`. Native runs prepend
`turbo on`. Use the first command only for a fresh directory.

```
python3 tools/replay_mazo_relocation.py local/mazo-relocation-replay
python3 tools/replay_mazo_relocation.py --check local/mazo-relocation-replay
python3 -m unittest discover -s tests -p test_mazo_relocation.py -v
```

The reviewed report SHA-256 is
`cd916c05e220f87fd15513ff6261316c2bd26b5d144526c885c0ff04aa8d3202`.
It records host and pack identities and the 12 receipt hashes. Each receipt
binds the script, log and WRAM dumps. New log paths and timings change these
hashes. Two fresh runs agreed on all 303 WRAM dumps and execution counters.
