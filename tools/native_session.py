"""Shared preflight, session files and non-overwriting practice save backups."""
import hashlib
from itertools import count
import json
import os
from pathlib import Path
import shutil
import sys

import native_build

from restoration_targets import RESTORATIONS

ROOT = Path(__file__).resolve().parents[1]


def check_build(target, rom=None):
    if target not in RESTORATIONS:
        raise SystemExit('unknown target: ' + target)
    cfg = json.loads((ROOT / 'config/restorations' / (target + '.json')).read_text())
    binary = ROOT / 'local/build' / target / RESTORATIONS[target]['binary']
    rom = rom.resolve() if rom else ROOT / 'local/restoration' / target / 'rom.sfc'
    if not rom.is_file() or not binary.is_file():
        raise SystemExit('missing build; run tools/m1.py build first')
    digest = hashlib.sha256(rom.read_bytes()).hexdigest()
    if digest != cfg['output']['sha256']:
        raise SystemExit('ROM identity differs from the config')
    if not os.access(binary, os.X_OK):
        raise SystemExit('game binary is not executable: ' + str(binary))
    receipt = json.loads((binary.parent / 'm1-build.json').read_text())
    if cfg.get('native_enhancements'):
        if receipt.get('target') != target or receipt.get('native_inputs_sha256') != native_build.inputs(target, binary.parent):
            print('warning: native build predates current inputs; rebuild before qualification', file=sys.stderr)
    if (receipt.get('rom_sha256') != digest or
            receipt.get('binary_sha256') != hashlib.sha256(binary.read_bytes()).hexdigest()):
        raise SystemExit('binary or ROM differs from the build receipt; rebuild first')
    return binary, rom


def prepare_session(binary, play_dir):
    (play_dir / 'saves').mkdir(parents=True, exist_ok=True)
    catalog = Path('mods/preloaded/packages')
    if (binary.parent / catalog).is_dir() and not (play_dir / catalog).exists():
        shutil.copytree(binary.parent / catalog, play_dir / catalog)
    config = play_dir / 'config.ini'
    if not config.exists():
        shutil.copy2(ROOT / 'recomp/m1-config.ini', config)
    return config


def backup_save(play_dir):
    current = play_dir / 'saves/save.srm'
    try:
        current.lstat()
    except FileNotFoundError:
        return
    if not current.is_file() or current.is_symlink():
        raise SystemExit('expected a regular save file: ' + str(current))
    for index in count():
        suffix = f'.{index}' if index else ''
        backup = current.with_name('save.srm.before-cheat' + suffix)
        try:
            if os.name == 'nt':
                current.rename(backup)  # Windows rename refuses existing destinations.
            else:
                os.link(current, backup)
        except FileExistsError:
            continue
        if os.name != 'nt':
            current.unlink()
        print('moved the earlier save to', backup)
        return
