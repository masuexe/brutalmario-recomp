# Native PC project guides

Start with [play and build instructions](../README.md). Older reports refer
to individual targets. Check their recorded identities before reusing a result.

| Task | Guides |
| --- | --- |
| Play or debug | [Save paths](native-launch-play.md) · [Terminal practice](native-player-cheats.md) · [In-game console](native-cheat-console.md) |
| Prepare a product | [Build and test](../README.md#build-and-test) · [Active inputs](content-restoration.md#active-product-inputs) · [Historical replay](content-restoration.md#preparing-products-r44-through-r52) |
| Restore content | [Roadmap](content-restoration.md) · [Native expansion](native-content-expansion.md) · [Routes](walkthrough-reference.md) |
| Identify music | [Version mapping](music-mapping.md) · [External music packs](native-region-packs.md) |
| Revisit Demo 1-1 | [Course survey](demo11-course-survey.md) · [Music and graphics batches](demo11-course-batches.md) · [Sprite relocations](demo11-sprites-blocked.md) · [CC actors](demo11-cc-sprites.md) · [HP bars](demo11-hp-bars.md) |
| Maintain local files | [Save backups and recovery](rollback.md) · [Capture storage](storage-maintenance.md) · [Fixture recovery](native-launch-play.md#historical-test-inputs) |
| Inspect historical Windows builds | [r14 product tool](product-tool.md) · [Legacy practice launcher](windows-practice-cheats.md) |

## Source inventory

User inputs remain in the sibling `patches/`, `references/`, and `roms/` directories. Inventory tools only read them. The M1 tools prepare a verified ROM copy and execute locally built tools; all downloaded sources, derived ROMs/code, executables, and captures stay under gitignored `local/`.

Reproduce the inventory with Python 3.12 (tested; no third-party packages):

```sh
mkdir -p local/reports
python3 tools/inventory.py ../patches ../references ../roms > local/reports/inventory.json
python3 tools/audit_content_versions.py --prepare-local-roms
```

The second tool verifies the supplied base and nine patches against `config/content-versions.json`, compares their image layouts and prepares isolated candidate copies under gitignored `local/content-versions/`. The two original target images remain separate. Donor preparation is not gameplay qualification; see the restoration roadmap for current limits.

## Historical checks

### Course restoration

- [World 1 route audit and integration limits](world1-route-audit.md)
- [World 1 room 106 graphics recovery candidate](world1-room106-restoration.md)
- [Independent Forest Star candidate, mechanics and both exits](star-world-forest-restoration.md)
- [Cumulative nine-star candidate and center completion boundary](star-world-center-restoration.md)
- [Lower-inner warp stars and the qualified 100-coin exit](star-world-lower-inner-restoration.md)
- [Lower-inner course/cap music mapping and listening check](lower-inner-music.md)
- [Center damage regression](center-damage-regression.md)
- [Special Warp Star cannon controls and ZSNES 1.51 comparison](center-cannon-flight.md)
- [Sky Star middle-right accepted stage and handoff policy](star-world-middle-right-restoration.md)
- [Star World upper-right accepted restoration](star-world-upper-right-restoration.md)
- [Star World middle-right dependency investigation](star-world-middle-right-investigation.md)
- [Snow Star lower-right accepted gameplay baseline](star-world-lower-right-restoration.md)
- [Deferred listening checks](audio-acceptance-queue.md)
- [Star World upper-left cave accepted restoration](star-world-upper-left-restoration.md)
- [Star World lower-left course restoration candidate](star-world-1-restoration.md)

### Source versions and recompilation

- [Versions and input inventory](versions.md)
- [Source analysis](source-analysis.md)
- [Patching and compatibility](compatibility.md)
- [Recompilation feasibility and M1 experiment](recomp-feasibility.md)
- [M1 results and reproduction](m1.md)

### Rendering and timing

- [Mosaic and start-screen rendering fixes](ppu-fixes.md)
- [File-menu background and persistent HDMA state fix](menu-background.md)
- [demoOnly1 shop selection highlight and raster palette fix](shop-cursor.md)
- [Timing investigation and resumable interrupt fix](timing.md)
- [Boot-load timing and the corrected CPU/APU clock ratio](boot-timing.md)
- [Loading boundaries and the PPU counter-read protocol](loading-timing.md)

### AOT coverage

- [Measured static recompilation coverage](aot-coverage.md)
- [Instruction timing for the pointer-read AOT leaf](aot-timing.md)
- [Indexed table-read AOT expansion](aot-indexed.md)
- [WRAM-store AOT expansion](aot-wram.md)
- [PPU write-event qualification before AOT promotion](aot-mmio-events.md)
- [Palette-port event timing and two-loop AOT expansion](aot-palette.md)
- [Indexed coordinate arithmetic and mixed accumulator widths](aot-coordinate.md)
- [Nested coordinate caller and deadline continuation](aot-caller.md)
- [Indexed sprite-entry loop and nested calls](aot-sprite.md)
- [Sprite-entry append loop and preserved Y](aot-sprite-y.md)
- [Bank-15 coordinate pair and word subtraction](aot-coordinate15.md)
- [Pointer and indexed-phase helper batch](aot-helpers.md)
- [Word buffer-index AOT expansion](aot-buffer-index.md)
- [Buffer-value AOT expansion and word stack order](aot-buffer-read.md)
- [Buffer-match flag AOT expansion and index-width correction](aot-buffer-flags.md)
- [WRAM record writers and nested-call AOT expansion](aot-records.md)

### Playtests and audio

- [User-reported manual playtests](playtesting.md)
- [Demo 1-1 music extraction](demo11-music-extraction.md)
- [Audio baseline and capture reproduction](audio.md)
- [Practice audio synchronization and WSLg output workaround](audio-sync.md)
- [Star-music timing probe](star-audio.md)

### demoOnly1 practice and fixes

- [demoOnly1 boss route and fast native pre-boss entry](boss-entry.md)
- [demoOnly1 map teleport, practice selector and location readout](level-select.md)
- [Lemmy castle spotlight seams investigation](lemmy-mask.md)
- [demoOnly1 all-completion and DK-coin practice cheat](completion-cheat.md)
- [Star World save checks, entrance survey and next restoration](star-hub-survey.md)
- [demoOnly1 death black-screen fix](death-black-screen.md)
