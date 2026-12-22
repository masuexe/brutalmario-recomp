"""Bind an enhanced product to the sources and build rules used by its host."""
import hashlib
import json
from pathlib import Path
import re

from restoration_targets import RESTORATIONS

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def stage_catalog(experiment, dst_mods):
    identity_text = (experiment / 'rom_identity.txt').read_text()
    gid_match = re.search(r'^game_id\s*=\s*(\S+)\s*$', identity_text, re.MULTILINE)
    sha_match = re.search(r'^expected_sha256\s*=\s*([0-9a-f]{64})\s*$', identity_text, re.MULTILINE)
    if not gid_match or not sha_match:
        raise ValueError('rom_identity.txt missing game_id or expected_sha256 for mod catalog')
    game_id, rom_sha = gid_match[1], sha_match[1]
    src_mods = ROOT / 'recomp/mods/preloaded/packages'
    for package in ('brutalmario.display', 'brutalmario.data_overlay'):
        src_file = src_mods / package / '1.0.0/manifest.toml'
        dst_file = dst_mods / src_file.relative_to(src_mods)
        dst_file.parent.mkdir(parents=True, exist_ok=True)
        text = src_file.read_text(encoding='utf-8')
        text = text.replace('@GAME_ID@', game_id).replace('@ROM_SHA256@', rom_sha)
        dst_file.write_text(text, encoding='utf-8')


def inputs(target, build, *, windows=False):
    """Include generated glue and actual runtime overrides, even for identical ROMs."""
    exp = ROOT / 'local/experiments' / RESTORATIONS[target]['binary']
    upstream = ROOT / 'local/upstream/snesrecomp'
    paths = [
        ROOT / 'config/restorations' / (target + '.json'),
        ROOT / 'config/runtime-patches.json', ROOT / 'config/upstreams.json',
        ROOT / 'tools/m1.py', ROOT / 'tools/native_build.py', ROOT / 'tools/native_runtime.py',
        exp / 'CMakeLists.txt', exp / 'rom_identity.txt',
        build / 'build.ninja', build / 'CMakeFiles/rules.ninja',
        build / 'snesrecomp_rom_identity/snesrecomp_rom_identity.h',
    ]
    cfg = json.loads(paths[0].read_text())
    if 'music_region_pack' in cfg:
        paths.append(ROOT / cfg['music_region_pack']['manifest'])
    roots = [ROOT / 'recomp', ROOT / 'local/runtime', ROOT / 'local/native-content-runtime' / target,
             exp / 'src', exp / 'recomp', upstream / 'runner/src', upstream / 'third_party']
    if windows:
        deps = ROOT / 'local/build-windows/demo11-native-product/_deps'
        paths.extend([ROOT / 'tools/package_public_beta.py', deps / 'sdl3-build/SDL3-static.lib'])
        roots.extend([deps / 'sdl3-src/include', deps / 'sdl3-build/include-revision'])
    for root in roots:
        paths.extend(p for p in root.rglob('*') if p.suffix in {'.c', '.h', '.cpp', '.hpp', '.inc'})
    files = {str(p.relative_to(ROOT)): digest(p) for p in sorted(paths)}
    return hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()


def verify_binary(target, binary, *, windows=False):
    build = ROOT / 'local/build' / target
    name = RESTORATIONS[target]['binary'] + ('.exe' if windows else '')
    directory = ROOT / 'local/build-windows' / target if windows else build
    path = directory / ('m1-build-windows.json' if windows else 'm1-build.json')
    receipt = json.loads(path.read_text())
    cfg = json.loads((ROOT / 'config/restorations' / (target + '.json')).read_text())
    if (binary != directory / name or
            receipt.get('binary_sha256') != digest(binary) or
            receipt.get('rom_sha256') != cfg['output']['sha256'] or
            receipt.get('audio_diagnostics') or
            receipt.get('target') != target or
            receipt.get('native_inputs_sha256') != inputs(target, build, windows=windows)):
        raise ValueError(f'{target}: stale or mismatched native build, rebuild before qualification')
    return receipt
