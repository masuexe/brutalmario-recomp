#!/usr/bin/env python3
"""Launch a built native target for a human player test.

The capture path forces dummy video and audio drivers and runs a script. This
launcher does the opposite: it keeps the desktop drivers, mounts the content
packs for the target and starts the game with a normal window. It checks the ROM
and binary identities first, so a stale build cannot be played by mistake.
"""
import argparse
import tempfile
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

from launch_native import environment
from native_session import backup_save, check_build, prepare_session
from restoration_targets import add_product_target


def historical_product_script(script, directory):
    # The unnumbered product predates the four-room intro starting in 1C5.
    # Keep the overworld wait and all subsequent writes shared with the active game.
    _, gate, rest = script.read_text().partition('\nuntil 0100 == 0e ')
    if not gate:
        raise SystemExit(f'missing overworld wait in {script}')
    intro = """turbo on
wait 600
press start 2
wait 180
press start 2
wait 900
press b 30
wait 180
press a 30
wait 180"""
    path = directory / script.name
    path.write_text(intro + gate + rest)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    add_product_target(parser)
    parser.add_argument('--lang', choices=['en', 'ja', 'auto'],
                        help='override runtime language via BM_LANG (en, ja, or auto)')
    parser.add_argument('--script', type=Path,
                        help='optional script file, for a smoke test')
    parser.add_argument('--print-env', action='store_true',
                        help='print the environment and exit')
    parser.add_argument('--complete-all', action='store_true',
                        help='open every saved level slot, overworld event and '
                             'switch before the player takes control')
    parser.add_argument('--special-zone', action='store_true',
                        help='apply the completion flags and warp straight to the '
                             'Special Zone map')
    parser.add_argument('--play-dir', type=Path,
                        help='session directory for saves; default local/play/<target>')
    args = parser.parse_args()

    if sum((args.complete_all, args.special_zone, bool(args.script))) > 1:
        raise SystemExit('choose one of --complete-all, --special-zone or --script')
    script = args.script.resolve() if args.script else None
    if args.complete_all:
        script = ROOT / 'recomp/inputs/cheat-complete-all.script'
    if args.special_zone:
        script = ROOT / 'recomp/inputs/cheat-special-zone.script'

    if script and not script.is_file():
        parser.error(f'missing script: {script}')
    binary, rom = check_build(args.target)
    env = environment(args.target, interactive=True)
    if args.lang is not None:
        env['BM_LANG'] = args.lang
    if args.print_env:
        for key in sorted(env):
            if key.startswith('BM_'):
                print(key + '=' + env[key])
        return

    play_dir = (args.play_dir or ROOT / 'local/play' / args.target).resolve()
    play_config = prepare_session(binary, play_dir)
    if script:
        captures = ROOT / 'local/captures'
        captures.mkdir(parents=True, exist_ok=True)
        scratch = tempfile.mkdtemp(dir=captures, prefix=f'play-{args.target}-')
        env['SNESRECOMP_DUMP_DIR'] = scratch
        if args.target == 'demo11-native-product' and (args.complete_all or args.special_zone):
            script = historical_product_script(script, Path(scratch))
        print('capture directory:', scratch)
    command = [str(binary), '--no-launcher',
               '--config', str(play_config),
               '--rom', str(rom)]
    if script:
        command += ['--script', str(script)]
    print('launch:', ' '.join(command))
    print('packs:', sum(1 for key in env if key.startswith('BM_') and 'PACK' in key.split('_')))
    print('session directory:', play_dir)
    if args.complete_all or args.special_zone:
        backup_save(play_dir)
    return subprocess.call(command, env=env, cwd=str(play_dir))


if __name__ == '__main__':
    sys.exit(main())
