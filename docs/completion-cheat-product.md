# All-levels and Special Zone practice starts

Run one of these commands from the repository root with a prepared native build.

```sh
python3 tools/play_native_target.py --complete-all
python3 tools/play_native_target.py --special-zone
```

Both commands start a fresh game, apply completion flags and return control on
the overworld. The second also moves the player to map 5 at `$0118/$0128`.
Use `--play-dir PATH` to choose a separate practice profile.

## Saves

The default profile is `local/play/<target>`. Before either practice start,
the launcher moves an existing `saves/save.srm` to `saves/save.srm.before-cheat`.
It appends `.1`, `.2` and so on when a backup already exists. Starting with a
saved file would skip the intro that the scripts expect. A normal launch
leaves the active save in place. Backups are not restored automatically.

The scripts change running WRAM. They do not write SRAM directly. The tests
use disposable profiles and do not qualify saving the synthetic progress or
earning an exit through gameplay.

## Build selection

Normal play and both practice modes use the same executable, ROM and mounted
packs **within each target**. The default r52 scripts wait for the four intro
rooms starting at `1C5`. The unnumbered historical product skips that sequence.
Waiting for `1C5` there timed out at frame 1211 before any completion write.

For `--target demo11-native-product` the launcher writes a temporary script in
the capture directory. It uses the original intro inputs and resumes the shared
script at the overworld wait. Explicit `--script` inputs are passed through.
Other historical revisions are outside this check.

| Linux target | Packs | ROM SHA-256 | Executable SHA-256 |
| --- | ---: | --- | --- |
| `demo11-native-product` | 45 | `a1c9d7c8f09399b60193302e33bb1c8111ac0fe8e5b1cb5684fb6f277fddbf91` | `5f90840b66cadcef11657d1fe3a26a026bc5980e98d0c538bba6d8c6e9d3231e` |
| `demo11-native-product-r52` | 71 | `be82cf49edd22a975fbce35ac7d570260494fc7812715fd2862f497504ce5948` | `b505a656482d3442b941069677ae65fb297419bf79df2ba84e0278d450a2bff4` |

The earlier `cheat-baseline` and `cheat-verify2` receipts identify a third ROM
(`52a4f80db23cadccfcc6cf9693a8e0b054556ae636bae3f0f58f0fb0ecde84c3`,
42 packs). Neither stored input matches its receipt hash. The old pixel
comparison cannot qualify either build above.

## Progress fields

Both scripts wait for overworld mode `$0E`, write these fields, clear
`$0109` and request a map reload through mode `$0B`.

| WRAM offset | Bytes | Purpose |
| --- | --- | --- |
| `$1EA2` | 96 × `$9F` | Saved level flags |
| `$1F02` | 15 × `$FF` | Overworld events |
| `$1F27` | 4 × `$01` | Switch palaces |
| `$1F2E` | `$60` | Synthetic completion counter |
| `$1F2F` | 12 × `$FF` | Dragon Coin flags |
| `$1182C` | 24 × `$00` | Custom midway masks at `$7F:182C` |

## Verification

```sh
python3 -m unittest discover -s tests -p test_completion_cheat.py -v
```

The tests inspect the launch command and pack paths, then run a copied host
with the chosen script in a temporary profile. Extra input after the script
dumps the map, presses A and waits for gameplay mode `$14`. The Special Zone
probe first moves right from `$0118` to `$0138`. Frame numbers come from
the host log.

| Target | Option | Map frame | First sampled gameplay frame | Room |
| --- | --- | ---: | ---: | --- |
| Historical product | `--complete-all` | 2424 | 2630 | `105` |
| Historical product | `--special-zone` | 2794 | 3111 | `116` |
| r52 | `--complete-all` | 1918 | 2052 | `104` |
| r52, English and Japanese | `--special-zone` | 2288 | 2597 | `116` |

These results cover assisted entry. The Special Zone shortcut bypasses the
center star at `$0178/$01A8` and the lower node at `$0178/$01C8`. It does
not verify the warp behavior of either node.
