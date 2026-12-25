"""Shared checks for the archived corridor capture series."""
import argparse
import array
import math
import wave
from pathlib import Path

from capture_dumps import SIZES, checked_tags, read
from recipe_checks import require, write_report
from restore_star_world_1 import sha

ROOT = Path(__file__).resolve().parents[1]
VIDEO = ('vram.bin', 'fb.bgrx', 'oam.bin', 'cgram.bin')
STATE = ('wram.bin', *VIDEO)


def dump(directory, tag, suffix):
    path = directory / f'{tag}.{suffix}'
    data = path.read_bytes()
    require(len(data) == SIZES[suffix], f'wrong dump size at {path}')
    return data


def compare(old, new, tags, suffixes=STATE):
    for tag in tags:
        for suffix in suffixes:
            require(dump(old, tag, suffix) == dump(new, tag, suffix),
                    f'{old.name} and {new.name} differ at {tag}.{suffix}')
    return len(tags) * len(suffixes)


def capture_receipt(directory, revision, *, interpreter=False, audio=False):
    receipt = read(directory / 'receipt.json')
    target = f'demo11-native-product-r{revision}'
    cfg = read(ROOT / 'config/restorations' / (target + '.json'))
    require(receipt['stage'] == 'native' and receipt['target'] == target and
            receipt['rom_sha256'] == cfg['output']['sha256'], f'{directory.name} target or ROM differs')
    require(receipt['interpreter_only_requested'] is interpreter and receipt['audio_diagnostics'] is audio,
            f'{directory.name} capture mode differs')
    script = (directory / 'input.script').read_bytes()
    prefix = b'' if audio else b'turbo on\n'
    require(script.startswith(prefix) and receipt['route_sha256'] == sha(script[len(prefix):]),
            f'{directory.name} capture input differs')
    log = (directory / 'run.log').read_text()
    require('exit: script quit after' in log and 'TIMEOUT' not in log and
            '[native-seven] rejected:' not in log, f'{directory.name} did not complete')
    return receipt, script


def capture_tags(directory, revision, *, interpreter=False):
    _, script = capture_receipt(directory, revision, interpreter=interpreter)
    return checked_tags(script, directory)


def check_audio(directory, revision, control):
    receipt, _ = capture_receipt(directory, revision, audio=True)
    require(receipt['route_sha256'] == read(control / 'receipt.json')['route_sha256'],
            f'{directory.name} audio route differs')


def unchanged(captures, pairs, revision):
    count = 0
    for candidate, parent in pairs:
        new, old = captures / candidate, captures / parent
        tags = capture_tags(new, revision)
        require(tags == capture_tags(old, revision - 1), f'{candidate} and {parent} checkpoints differ')
        count += compare(old, new, tags)
    return count


def wav_rms(path):
    with wave.open(str(path), 'rb') as source:
        require(source.getsampwidth() == 2, f'{path} expected 16-bit samples')
        rate, channels = source.getframerate(), source.getnchannels()
        data = array.array('h')
        data.frombytes(source.readframes(source.getnframes()))

    def rms(samples):
        return math.sqrt(sum(x * x for x in samples) / len(samples)) if samples else 0.0

    step = rate * channels
    windows = (rms(data[i:i + step]) for i in range(0, len(data) - step + 1, step))
    return rms(data), max(windows, default=0.0), len(data) / step


def run(qualify, default):
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=default)
    path = parser.parse_args().output
    write_report(path, qualify())
    print(path)
