#!/usr/bin/env python3
"""Snapshot the restoration state so a migration can be reverted.

Copies every recipe-backed restoration ROM, the native build receipts and binaries,
the practice tree and local saves into `local/backups/<label>-<timestamp>/`, with a JSON
manifest of SHA-256 identities and the current git HEAD. Read-only with respect to
the live tree; nothing is deleted or moved.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b''):
            digest.update(chunk)
    return digest.hexdigest()


def git_head():
    try:
        return subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True,
                              text=True, check=True).stdout.strip()
    except Exception:
        return None


def save_files():
    """Include backups and nested practice sessions, even without a build receipt."""
    def walk(folder):
        for child in folder.iterdir():
            if child.is_symlink():
                raise ValueError(f'cannot snapshot a symbolic link: {child}')
            if child.is_dir():
                yield from walk(child)
            elif 'saves' in child.relative_to(ROOT).parts[:-1]:
                if not child.is_file():
                    raise ValueError(f'expected a regular save file: {child}')
                yield child.relative_to(ROOT)

    for name in ('saves', 'local/play', 'local/build', 'local/build-windows'):
        folder = ROOT / name
        if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
            raise ValueError(f'expected a save search directory: {folder}')
        if folder.is_dir():
            yield from walk(folder)


def save_digests():
    return {path: sha(ROOT / path) for path in sorted(save_files())}


def backup_profiles(destination, files, *, saves_only):
    records = {}
    for path, digest in files.items():
        if not saves_only and path.is_relative_to('local/play'):
            # The full snapshot already includes the complete practice tree.
            copy = destination / 'saves' / path.relative_to('local/play')
        else:
            copy = destination / 'profiles' / path
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / path, copy)
        if sha(copy) != digest:
            raise ValueError(f'save changed during backup: {path}')
        records[path.as_posix()] = {
            'path': copy.relative_to(destination).as_posix(),
            'sha256': digest, 'bytes': copy.stat().st_size,
        }
    if save_digests() != files:
        raise ValueError('saves changed during backup')
    return records


def backup_builds(destination, manifest):
    recipes = sorted((ROOT / 'config/restorations').glob('*.json'))
    for recipe in recipes:
        config = json.loads(recipe.read_text())
        target = config['id']
        rom = ROOT / 'local/restoration' / target / 'rom.sfc'
        if not rom.is_file():
            continue
        copy = destination / 'roms' / (target + '.sfc')
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(rom, copy)
        manifest['roms'][target] = {'sha256': sha(copy), 'bytes': copy.stat().st_size}
        build = ROOT / 'local/build' / target
        receipt = build / 'm1-build.json'
        if receipt.is_file():
            info = json.loads(receipt.read_text())
            candidates = [p for p in build.iterdir() if p.is_file() and p.suffix == '' and p.stat().st_size > 100000] if build.is_dir() else []
            record = {'receipt': info}
            if candidates:
                source = candidates[0]
                copy_binary = destination / 'binaries' / source.name
                copy_binary.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, copy_binary)
                record['binary'] = {'name': source.name, 'sha256': sha(copy_binary), 'bytes': copy_binary.stat().st_size}
            manifest['binaries'][target] = record

    saves = ROOT / 'local/play'
    if saves.is_dir():
        target_saves = destination / 'saves'
        shutil.copytree(saves, target_saves)
        manifest['saves'] = {'path': 'saves', 'files': sum(1 for _ in target_saves.rglob('*') if _.is_file())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--label', required=True)
    parser.add_argument('--saves-only', action='store_true',
                        help='copy only saves and their backups, preserving source paths')
    args = parser.parse_args()
    if not re.fullmatch(r'[\w-][\w. -]*', args.label):
        parser.error('use a simple backup label without path separators')
    stamp = time.strftime('%Y%m%d-%H%M%S')
    destination = ROOT / 'local/backups' / f'{args.label}-{stamp}'
    if (ROOT / 'local').is_symlink() or destination.parent.is_symlink():
        parser.error('expected local and local/backups to be real directories')
    files = save_digests()
    if args.saves_only and not files:
        parser.error('no saves found in the standard locations')
    try:
        destination.mkdir(mode=0o700, parents=True)
    except FileExistsError:
        raise SystemExit(f'backup directory already exists: {destination}')
    manifest = {'label': args.label, 'created': stamp, 'git_head': git_head(),
                'roms': {}, 'binaries': {}}
    if not args.saves_only:
        backup_builds(destination, manifest)
    manifest['profiles'] = backup_profiles(destination, files, saves_only=args.saves_only)

    manifest_path = destination / 'manifest.json'
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
    print('backup:', destination.relative_to(ROOT))
    print('roms:', len(manifest['roms']), 'binaries:', len(manifest['binaries']))
    print('saves:', len(manifest['profiles']), 'files')
    print('manifest sha256:', sha(manifest_path))


if __name__ == '__main__':
    main()
