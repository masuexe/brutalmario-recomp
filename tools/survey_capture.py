"""Run M1 survey fixtures without replacing captures from earlier runs."""
from pathlib import Path
import re
import subprocess
import sys
from uuid import uuid4

from capture_dumps import SIZES, checked_tags, read
from recipe_checks import require
from restoration_targets import RESTORATIONS
from restore_star_world_1 import sha

ROOT = Path(__file__).resolve().parents[1]


def capture_dir(name):
    require(re.fullmatch(r'[A-Za-z0-9_-]+', name), f'invalid capture name {name!r}')
    return ROOT / 'local/captures' / name


def fresh_name(stem):
    return f'{stem}-{uuid4().hex[:12]}'


def sample_bytes(directory, tag, suffix):
    path = directory / f'{tag}.{suffix}'
    data = path.read_bytes()
    require(len(data) == SIZES[suffix] and any(data), f'incomplete or empty sample {path}')
    return data


def verify_capture(directory, host, target, script):
    require(host in ('reference', 'native') and target in RESTORATIONS, 'unknown survey host or target')
    receipt = read(directory / 'receipt.json')
    cfg = read(ROOT / 'config/restorations' / (target + '.json'))
    require(receipt['target'] == target and receipt['stage'] == host and
            receipt['rom_sha256'] == cfg['output']['sha256'], f'{directory.name} target or host differs')
    data = script.read_bytes()
    require(receipt['route_sha256'] == sha(data), f'{directory.name} script differs')
    log = (directory / 'run.log').read_text()
    require(receipt['interpreter_only_requested'] is False and receipt['audio_diagnostics'] is False and
            receipt['renderer_override'] is None and receipt['audio_device_rate_override'] is None,
            f'{directory.name} nonstandard survey options')
    if host == 'native':
        binary = ROOT / 'local/build' / target / RESTORATIONS[target]['binary']
        build = read(binary.parent / 'm1-build.json')
        for key in ('target', 'rom_sha256', 'analysis', 'runtime_patches', 'native_content'):
            require(receipt[key] == build[key], f'{directory.name} build {key} differs')
        require(receipt['host_binary_sha256'] == build['binary_sha256'] and
                receipt['lle_bounce_override'] == 'upstream default' and
                receipt['separate_echo_compatibility'] == '1' and receipt['apu_master_clock_override'] == '1' and
                (directory / 'input.script').read_bytes() == b'turbo on\n' + data,
                f'{directory.name} native input or mode differs')
        finished = 'exit: script quit after' in log and '[native-seven] rejected:' not in log
    else:
        binary = ROOT / 'local/build/snesref/snesref'
        require(receipt['reference_core_options'] == 'snes9x_echo_buffer_hack=enabled' and
                receipt['native_content'] is None, f'{directory.name} reference configuration differs')
        finished = ' quit' in log and '[wav closed:' in log
    require(receipt['host_binary_sha256'] == sha(binary.read_bytes()), f'{directory.name} host binary differs')
    require(finished and 'TIMEOUT' not in log and 'timed out' not in log and 'BRK' not in log,
            f'{directory.name} incomplete run')
    for tag in checked_tags(data, directory):
        sample_bytes(directory, tag, 'wram.bin')
    return receipt


def capture(host, target, script, name, *, timeout=300):
    directory = capture_dir(name)
    if directory.exists() or directory.is_symlink():
        raise FileExistsError(f'capture exists, use a fresh name for {directory}')
    subprocess.run([sys.executable, str(ROOT / 'tools/m1.py'), host, '--target', target,
                    '--script', str(script), '--capture', name],
                   cwd=ROOT, check=True, capture_output=True, text=True, timeout=timeout)
    verify_capture(directory, host, target, script)
    return directory


def run_survey(host, target, cases):
    failures = []
    for number, script, name in cases:
        try:
            directory = capture_dir(name)
            if directory.exists():
                try:
                    verify_capture(directory, host, target, script)
                except (OSError, KeyError, ValueError, TypeError) as error:
                    raise ValueError(f'{error}. Existing capture preserved, use a fresh --prefix') from error
                print(f'{number:03X} already captured')
            else:
                capture(host, target, script, name, timeout=180)
                print(f'{number:03X} captured')
        except (OSError, KeyError, ValueError, TypeError, subprocess.SubprocessError) as error:
            failures.append((f'{number:03X}', str(error)))
            print(f'{number:03X} failed: {error}', file=sys.stderr)
    return failures
