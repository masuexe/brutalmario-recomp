"""Isolated sprite captures and replay evidence shared by the route checks."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import shutil

import m1
import native_build
import native_runtime
from prepare_rom import verify
from restoration_targets import RESTORATIONS
from sprite_gap_checks import ROOT, read, require, sha

CONFIG = ROOT / 'recomp/m1-config.ini'
CORE_OPTIONS = 'snes9x_echo_buffer_hack=enabled'
FRONTEND = ROOT / 'local/build/snesref/snesref'
CORE = ROOT / 'local/upstream/snes9x/libretro/snes9x_libretro.so'
CASTLE_CHECKPOINTS = {
    'title': 600, 'intro': 1686, 'map': 2108, 'donor_map': 2711, 'donor_entry': 2982,
    'donor_idle': 3582, 'castle_entry': 3853, 'castle_idle': 4453,
}


def check_timing(directory, expected):
    log = (directory / 'run.log').read_text()
    events = re.findall(r'^script f=(\d+) (?:dump (\w+) (?:ok|fb=\d+x\d+ .*)|quit)$', log, re.M)
    require([(tag, int(frame)) for frame, tag in events] == [*expected.items(), ('', max(expected.values()))],
            f'{directory.name} dump timing or quit differs')


def reference_rom(host):
    if host == 'demo11-base':
        return ROOT / 'local/restoration/demo11-base/rom.sfc'
    return ROOT / 'local/content-versions' / host / 'rom.sfc'


def reference_host(host):
    manifest = 'restorations/demo11-base.json' if host == 'demo11-base' else host + '-donor.json'
    spec = read(ROOT / 'config' / manifest)['output']
    verify(reference_rom(host).read_bytes(), spec, host)
    return dict(rom_sha256=spec['sha256'], frontend_sha256=sha(FRONTEND.read_bytes()),
                core_sha256=sha(CORE.read_bytes()), reference_core_options=CORE_OPTIONS)


def reference_command(directory, route, host, env):
    env.update(SNESREF_HEADLESS='1', SNESREF_WRAM_FILL='0', SNESREF_SCRIPT=str(route),
               SNESREF_CORE_OPTIONS=CORE_OPTIONS,
               SNESREF_DUMP_DIR=str(directory), SNESREF_TRACE_FILE=str(directory / 'wram.jsonl'),
               SNESREF_WAV=str(directory / 'audio.wav'))
    return [FRONTEND, CORE, reference_rom(host)]


def native_host(target):
    """Identify an installed historical host by its executable, ROM and mounted data."""
    build = ROOT / 'local/build' / target
    binary = build / RESTORATIONS[target]['binary']
    cfg = read(ROOT / 'config/restorations' / (target + '.json'))
    receipt = (native_build.verify_binary(target, binary) if cfg.get('native_enhancements')
               else read(build / 'm1-build.json'))
    verify((ROOT / 'local/restoration' / target / 'rom.sfc').read_bytes(), cfg['output'], target)
    require(receipt['rom_sha256'] == cfg['output']['sha256'], f'{target} build ROM differs')
    require(sha(binary.read_bytes()) == receipt['binary_sha256'], f'{target} host binary differs')
    provider = native_runtime.provider(target)
    require(provider in (native_runtime.native_sprite, native_runtime.native_sprite_gap,
                         native_runtime.native_mazo),
            f'{target} is not a native sprite target')
    content = receipt['native_content']
    if provider is native_runtime.native_sprite:
        _, spec = provider.settings(target)
        require(all(content[key] == spec[key] for key in ('code', 'graphics')), 'build packs differ')
    else:
        require(content['packs'] == provider.packs(target), 'build packs differ')
    mounted = {}
    native_runtime.mount(provider, target, mounted)
    return dict(rom_sha256=receipt['rom_sha256'], binary_sha256=receipt['binary_sha256'],
                config_sha256=sha(CONFIG.read_bytes()),
                packs={key: sha(Path(path).read_bytes()) for key, path in mounted.items()})


def fixture(host, identity, path, data):
    return dict(host=host, identity_sha256=sha(json.dumps(identity, sort_keys=True).encode()),
                script=path.name, script_sha256=sha(data))


def commands(script):
    return [line for line in script.splitlines() if not line.lstrip().startswith(b'#')]


def dump_tags(script):
    tags = []
    for line in script.decode().splitlines():
        parts = line.partition('#')[0].split()
        if parts and parts[0] == 'dump':
            require(len(parts) == 2 and re.fullmatch(r'[\w.-]+', parts[1]), 'invalid dump command')
            tags.append(parts[1])
    require(tags and len(tags) == len(set(tags)), 'script requires distinct dump names')
    return tags


def outputs(directory, script):
    log = (directory / 'run.log').read_bytes()
    require(re.search(rb'^script f=\d+ quit\s*$', log, re.M) and b'BRK' not in log
            and b'timed out' not in log and b'[native-seven] rejected:' not in log,
            f'{directory.name} did not finish cleanly')
    result = {'run.log': sha(log)}
    for tag in dump_tags(script):
        path = directory / (tag + '.wram.bin')
        data = path.read_bytes()
        require(len(data) == 131072, f'{path} WRAM size differs')
        result[path.name] = sha(data)
    return result


def capture(directory, script, receipt, *, reference=False):
    directory.mkdir()
    route = directory / 'input.script'
    route.write_bytes(script)
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(('BM_', 'M1_', 'SNESRECOMP_', 'SNESREF_'))}
    if not reference:
        target = receipt['host']
        build = ROOT / 'local/build' / target
        rom = ROOT / 'local/restoration' / target / 'rom.sfc'
        # The host looks for settings and saves beside its executable.
        binary = directory / RESTORATIONS[target]['binary']
        shutil.copy2(build / binary.name, binary)
        identity = native_host(target)
        require(fixture(target, identity, Path(receipt['script']), script) == receipt
                and sha(binary.read_bytes()) == identity['binary_sha256'],
                'native host or script changed before capture')
        env.update(SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy', SNESRECOMP_REWIND='0',
                   SNESRECOMP_DUMP_DIR=str(directory), SNESRECOMP_SEPARATE_ECHO='1',
                   SNESRECOMP_APU_MASTER_CLOCK='1', SNESRECOMP_COVERAGE_DIR=str(directory / 'coverage'))
        native_runtime.mount(native_runtime.provider(target), target, env)
        command = [binary, '--no-launcher', '--config', CONFIG, '--coverage-capture=on',
                   '--script', route, '--rom', rom]
    else:
        host = receipt['host']
        require(fixture(host, reference_host(host), Path(receipt['script']), script) == receipt,
                'reference host or script changed before capture')
        command = reference_command(directory, route, host, env)
    m1.run(command, log=directory / 'run.log', cwd=directory, env=env, seconds=300)
    if not reference:
        binary.unlink()
    record = dict(receipt, outputs=outputs(directory, script))
    (directory / 'receipt.json').write_text(json.dumps(record, indent=2) + '\n')


def capture_cases(root, cases, donors):
    """Run named (script, receipt) cases in a fresh, isolated directory."""
    m1.verify_upstreams()
    root.mkdir(parents=True, exist_ok=False)

    def run(case):
        name, script, receipt = case
        capture(root / name, script, receipt, reference=receipt['host'] in donors)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(run, cases))


def check_capture(directory, script, expected):
    receipt = read(directory / 'receipt.json')
    recorded = receipt.pop('outputs', None)
    require(receipt == expected, f'{directory.name} host or script receipt differs')
    require((directory / 'input.script').read_bytes() == script, f'{directory.name} script differs')
    require(outputs(directory, script) == recorded, f'{directory.name} log or WRAM differs')
    return sha((directory / 'receipt.json').read_bytes())


def run_replay(description, replay, check):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument('directory', type=Path, help='fresh directory under local/ or a replay with --check')
    parser.add_argument('--check', action='store_true', help='verify a replay without starting the hosts')
    args = parser.parse_args()
    root = args.directory.resolve()
    if not root.is_relative_to(ROOT / 'local'):
        parser.error('choose a directory under local/')
    output = root / 'report.json'
    if args.check:
        result = check(root)
    else:
        result = replay(root, create=True)
        with output.open('x') as f:
            json.dump(result, f, indent=2)
            f.write('\n')
    print(output, sha(output.read_bytes()))
    return result
