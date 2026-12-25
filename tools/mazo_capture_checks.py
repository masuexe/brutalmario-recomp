"""Receipt and preserved-route checks shared by the bounded Mazo fixtures."""
import re

from capture_dumps import PRESERVED_ROUTES, read, require, unchanged_route
from native_mazo import ROOT, identity
from qualify_native_seven import native_capture as parent_capture
from restoration_targets import RESTORATIONS
from restore_star_world_1 import sha

BASE = 'demo11-native-sprite9e'
DONOR_ROM = '94092a0fdbf9d92e8f638b7defba41b7c93e70ea0ea56d976a032e6eac6b73e1'


def donor_capture(directory, script):
    receipt = read(directory / 'receipt.json')
    require(receipt['rom_sha256'] == DONOR_ROM, 'mazo donor ROM differs')
    require(read(ROOT / 'config/mazo-donor.json')['output']['sha256'] == DONOR_ROM,
            'mazo donor manifest differs')
    route = (ROOT / script).read_bytes()
    require(receipt['script_sha256'] == sha(route) and (directory / 'input.script').read_bytes() == route,
            'mazo donor script differs')
    for field, path in (('frontend_sha256', 'local/build/snesref/snesref'),
                        ('core_sha256', 'local/upstream/snes9x/libretro/snes9x_libretro.so')):
        require(receipt[field] == sha((ROOT / path).read_bytes()), f'mazo donor {field} differs')
    require(receipt['reference_core_options'] == 'snes9x_echo_buffer_hack=enabled' and
            receipt['diagnostic_core_override'] is None, 'reference configuration differs')
    log = (directory / 'run.log').read_text()
    require(' quit' in log and '[wav closed:' in log and 'TIMEOUT' not in log,
            'donor capture did not complete')
    return receipt


def native_capture(directory, target, script):
    receipt = read(directory / 'receipt.json')
    cfg = read(ROOT / 'config/restorations' / (target+'.json'))
    build = read(ROOT / 'local/build' / target / 'm1-build.json')
    require(receipt['target'] == target and receipt['stage'] == 'native', 'native role differs')
    require(receipt['rom_sha256'] == cfg['output']['sha256'] == build['rom_sha256'],
            'native ROM differs')
    binary = ROOT / 'local/build' / target / RESTORATIONS[target]['binary']
    require(receipt['host_binary_sha256'] == build['binary_sha256'] == sha(binary.read_bytes()),
            'binary differs')
    require(receipt['native_content'] == build['native_content'] == identity(target),
            'native module identity differs')
    require(receipt['analysis'] == build['analysis'] and
            receipt['runtime_patches'] == build['runtime_patches'], 'build identity differs')
    banks = {(int(pack['address'], 16) >> 16) & 0x7f for pack in receipt['native_content']['packs']}
    nodes = read(directory / 'program-manifest.json')['nodes']
    require(not any(((int(key.split(':')[0], 16) >> 16) & 0x7f) in banks for key in nodes),
            'AOT node overlaps a split bank')
    route = (ROOT / script).read_bytes()
    require(receipt['route_sha256'] == sha(route), 'route differs')
    require((directory / 'input.script').read_bytes() == b'turbo on\n' + route,
            'executed input copy differs')
    log = (directory / 'run.log').read_text()
    require('exit: script quit after' in log and 'TIMEOUT' not in log, 'capture did not complete')
    require('[native-seven] rejected:' not in log, 'native startup was rejected')
    return receipt, log


def entry_execution(directory, target, script):
    receipt, log = native_capture(directory, target, script)
    require(receipt['native_content']['kind'] == 'immutable-mazo-entry', 'mazo module identity differs')
    count = re.search(r'\[native-seven\] bank=A2 resolutions=(\d+) '
                      r'executed_page_instructions=(\d+)', log)
    require(count and int(count.group(1)) > 0 and int(count.group(2)) > 0,
            'the A2 module view did not execute')
    return int(count.group(1)), int(count.group(2))


def regressions(target, prefix, parent_prefix):
    comparisons = []
    for name, script in PRESERVED_ROUTES:
        old = ROOT / 'local/captures' / (parent_prefix+'-'+name)
        new = ROOT / 'local/captures' / (prefix+'-'+name)
        parent_capture(old, BASE, script)
        native_capture(new, target, script)
        comparisons.extend(unchanged_route(name, old, new, (ROOT / script).read_bytes()))
    return comparisons
