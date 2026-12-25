#!/usr/bin/env python3
"""Run Windows practice sessions with the shared practice script.

Select the active product explicitly to use its verified Windows build.
Historical targets keep the original r14 launcher and fixed waits.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

import native_build
from host_launch import host_command, host_environment, pack_environment
from native_session import backup_save, prepare_session
from restoration_targets import ACTIVE_PRODUCT, RESTORATIONS
from practice_script import add_practice_arguments, build_script, coordinate, session_script

SHIPPED_BUNDLE = ROOT / 'local/release/product-r14-event30-v2'
SHIPPED_BINARY = SHIPPED_BUNDLE / 'bin' / 'BrutalMario.exe'
SHIPPED_ROM_SHA = 'a1c9d7c8f09399b60193302e33bb1c8111ac0fe8e5b1cb5684fb6f277fddbf91'


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def rewrite_identity(source, old_sha, new_sha, output):
    """Copy the executable and replace every baked ROM digest with the target.

    The build stores the digest three times: one hex string for the launcher
    warning and two binary arrays for the program module and the mod catalog.
    All three must name the selected ROM, or the runtime refuses it.
    """
    old_binary = bytes.fromhex(old_sha)
    new_binary = bytes.fromhex(new_sha)
    old_ascii = old_sha.encode('ascii')
    new_ascii = new_sha.encode('ascii')
    data = bytearray(source.read_bytes())
    binary_hits = 0
    cursor = 0
    while True:
        found = data.find(old_binary, cursor)
        if found < 0:
            break
        data[found:found + 32] = new_binary
        binary_hits += 1
        cursor = found + 32
    ascii_hits = data.count(old_ascii)
    if ascii_hits:
        data = bytearray(bytes(data).replace(old_ascii, new_ascii))
    if binary_hits == 0 or ascii_hits == 0:
        raise SystemExit('the shipped executable does not carry the expected digest; '
                         'refusing to patch an unknown binary')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(bytes(data))
    # WSL interop runs the Windows image through its Linux path, so the copy
    # needs the execute bit before it can start.
    output.chmod(0o755)
    return {'binary_digest_sites': binary_hits, 'ascii_digest_sites': ascii_hits,
            'output_sha256': sha256(bytes(data))}


def add_music(script_text, slot):
    """Return the script with one music-slot request before the trailing stop.

    The Linux launcher has no music switch, so this write stays local to the
    Windows launcher instead of changing the shared cheat encoding.
    """
    slot &= 0xFF
    block = ('\n# Practice only: request a music slot.\n'
             'forcepoke 0dda %02x\nforcepoke 1dfb %02x\n' % (slot, slot))
    return script_text.replace('turbo off\n', block + 'turbo off\n')


def uses_verified_windows_build(target, config=None):
    if target == ACTIVE_PRODUCT:
        return True
    if config is None:
        path = ROOT / 'config/restorations' / (target + '.json')
        if path.is_file():
            config = json.loads(path.read_text())
    return bool(config and config.get('native_enhancements'))


def active_image(target, override):
    name = RESTORATIONS[target]['binary'] + '.exe'
    binary = ROOT / 'local/build-windows' / target / name
    try:
        receipt = native_build.verify_binary(target, binary, windows=True)
        image = (override or binary).read_bytes()
        if sha256(image) != receipt['binary_sha256']:
            raise ValueError('executable differs from the verified Windows build')
        return image
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(f'Check the Windows build for {target}: {error}') from error


def launch(args, executable, rom, script_path, config_path, *, verified_build=False):
    play_dir = script_path.parent
    packs = pack_environment(args.target, 'windows')
    environment = host_environment('windows', packs)
    command = host_command('windows', executable, config=config_path, rom=rom, script=script_path)
    print('launch:', ' '.join(command))
    print('packs:', len(packs))
    if verified_build and args.complete_all:
        backup_save(play_dir)
    result = subprocess.run(command, env=environment, cwd=str(play_dir))
    return result.returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--target', default='demo11-overworld-music')
    add_practice_arguments(parser)
    parser.add_argument('--music', type=coordinate, metavar='SLOT', help='request a music slot')
    parser.add_argument('--play-dir', type=Path, help='session directory; default local/play/<target>-windows')
    parser.add_argument('--exe', type=Path, help='Windows executable override for the selected target')
    parser.add_argument('--dry-run', action='store_true', help='prepare the executable and script, then stop')
    args = parser.parse_args()

    if args.target not in RESTORATIONS:
        raise SystemExit('unknown target: ' + args.target)
    play_dir = (args.play_dir or ROOT / 'local/play' / (args.target + '-windows')).resolve()
    config_path_json = ROOT / 'config/restorations' / (args.target + '.json')
    config = json.loads(config_path_json.read_text()) if config_path_json.is_file() else None
    verified_build = uses_verified_windows_build(args.target, config)
    script_text = session_script(args, play_dir, historical_windows=not verified_build)
    if args.music is not None:
        script_text = add_music(script_text, args.music)
    if args.emit:
        args.emit.write_text(script_text)
        print('wrote', args.emit)
        return 0

    if config is None:
        raise SystemExit(f'missing restoration config: {config_path_json}')
    rom = ROOT / 'local/restoration' / args.target / 'rom.sfc'
    if not rom.is_file():
        raise SystemExit('missing ROM; run the restoration builder first')
    rom_sha = sha256(rom.read_bytes())
    if rom_sha != config['output']['sha256']:
        raise SystemExit('ROM identity differs from the config')

    if verified_build:
        image = active_image(args.target, args.exe)
        # As in the package build, both platforms use the staged mod catalog.
        catalog_host = ROOT / 'local/build' / args.target / RESTORATIONS[args.target]['binary']
        config_path = prepare_session(catalog_host, play_dir)
    else:
        play_dir.mkdir(parents=True, exist_ok=True)
        source = (args.exe or SHIPPED_BINARY).resolve()
        if not source.is_file():
            raise SystemExit('missing Windows executable: ' + str(source))
        executable = play_dir / 'BrutalMario.exe'
        identity = rewrite_identity(source, SHIPPED_ROM_SHA, rom_sha, executable)
        print('patched Windows executable:', executable)
        print('  digest sites:', identity['binary_digest_sites'], 'binary,',
              identity['ascii_digest_sites'], 'hex string')
        (play_dir / 'saves').mkdir(parents=True, exist_ok=True)
        config_path = play_dir / 'config.ini'
        if not config_path.exists():
            config_path.write_bytes((SHIPPED_BUNDLE / 'config' / 'config.ini').read_bytes())

    script_path = play_dir / 'cheat.script'
    script_path.write_text(script_text)
    print('session directory:', play_dir)
    if args.dry_run:
        print('dry run: checked executable and wrote script')
        return 0

    if not verified_build:
        return launch(args, executable, rom, script_path, config_path, verified_build=False)

    # The host writes keybinds next to its executable. Keep them in the session
    # and leave the build untouched even when WSL needs the execute bit.
    with tempfile.NamedTemporaryFile(dir=play_dir, suffix='.exe', delete_on_close=False) as staged:
        staged.write(image)
        staged.close()
        executable = Path(staged.name)
        executable.chmod(0o755)
        return launch(args, executable, rom, script_path, config_path, verified_build=True)


if __name__ == '__main__':
    sys.exit(main())
