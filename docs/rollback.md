# Back up saves and recover a build

## Save snapshot

Close sessions that write to the profiles being backed up. Run this from
the repository root before archiving an old build.

```sh
python3 tools/backup_state.py --saves-only --label before-archive
```

The snapshot mirrors the root `saves/` directory and every `saves/` directory
under `local/play`, `local/build` and `local/build-windows`. It includes backups
and nested practice sessions even when a build has no ROM or receipt. Back up
custom play directories elsewhere and standalone installations separately.
The scan rejects symlinks in the searched trees.

Use the printed directory under `local/backups/`. Check the printed SHA-256
of `manifest.json` before recovery. The `profiles` keys are original paths
relative to the repository. Each record gives the snapshot path, size and
SHA-256. A failed backup can leave a partial directory. Only use a snapshot
from a successful run with a matching manifest.

For a restore test, copy `profiles/` from a saves-only snapshot to an empty
directory. Check each file against the recorded size and digest. To load
one profile, pass the restored parent of its `saves/` directory to
`tools/play_native_target.py --play-dir` with the matching target. Work on
a copy so the game cannot change the backup or overwrite newer progress.
These snapshots stay on the same machine. Keep a separate copy for disk
failure recovery.

## Build recovery

Omit `--saves-only` to also snapshot available recipe-backed ROMs, native
build receipts, binaries and the entire practice tree. Full snapshots keep
the practice tree under `saves/`. Use each profile record's `path` to locate
the saved bytes. Keep the matching packs, patches and source inputs separately.

Use the [active preparation workflow](content-restoration.md#active-product-inputs)
for the current product. Older targets may require a [historical replay](content-restoration.md#preparing-products-r41-through-r52).
Before archiving, retain accepted baselines and check for tests that read
the old host or receipt. Preserve the original layout in the archive.
Restore into an isolated workspace, verify the identities and run the
target's qualifier before relying on the build.

## Archiving generated versions

The default r52 build uses the US base and BMPT patch. A full historical
replay starts at r40. Before moving older generated files, check the
[ROM and content chains](content-restoration.md#optional-archive-checks),
the module inputs and the tests. For example, the sprite 07, 2D and 2E
recipes still name r26, r30 and r31 respectively.

Compare the whole pack list as well as the ROM. The r36 and r39 ROMs
and packs match. The r40 ROM also matches, but slot 03 in its music pack
differs. Even identical payloads can require different native hosts.

Keep historical recipes in Git. Preserve the original relative paths and
receipts in private storage and test extraction into an empty directory.
Verify archived music blocks before moving them. The suite only checks
the blocks of packs present in the checkout.

## Snapshot taken before the 1-1 migration

| Item | Value |
| --- | --- |
| Backup | `local/backups/pre-room105-migration-20261023-051544/` |
| Manifest SHA-256 | `1ce4f05fd66c19c35ae2f34cc40935c8ff538f0d02fc09624c64c3dd5bfe186d` |
| ROMs / binaries / save files | 17 / 17 / 860 |
| Git HEAD | `b08067bfd37ac2176d95be041ca10c1f5a0dd182` |
| Head target | `demo11-extra-graphics` |
| Head binary SHA-256 (prefix) | `3520b3a1622fbcc2` |
