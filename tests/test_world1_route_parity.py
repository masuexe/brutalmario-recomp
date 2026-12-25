"""Prove that final-state comparisons follow commands, not filename sorting."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import qualify_demo11_world1_routes as routes


class RouteParityTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.enterContext(patch.object(routes, 'ROOT', self.root))
        self.enterContext(patch.object(routes, 'ROUTES', [('case', 'case.script')]))
        self.output = self.root / 'reports/result.json'
        script = b'dump title\ndump completed_map\nquit\n'
        rom = b'fixture'
        target = routes.HEAD
        sha = routes.sha
        self.put('recomp/inputs/case.script', script)
        self.put(f'local/restoration/{target}/rom.sfc', rom)
        self.put(f'config/restorations/{target}.json', json.dumps(
            dict(output=dict(size=len(rom), sha256=sha(rom)))).encode())
        self.put(f'local/build/{target}/m1-build.json', json.dumps(
            dict(rom_sha256=sha(rom), binary_sha256=sha(b'native'))).encode())
        self.put(f'local/build/{target}/{routes.BINARY}', b'native')
        self.put('local/build/snesref/snesref', b'reference')
        self.hosts = {}
        for host, prefix in [('reference', 'd11-w1-'), ('native', 'd11-w1n-')]:
            directory = self.root / 'local/captures' / (prefix + 'case')
            self.hosts[host] = directory
            receipt = dict(stage=host, target=target, rom_sha256=sha(rom),
                           host_binary_sha256=sha(host.encode()), route_sha256=sha(script))
            self.put(directory / 'receipt.json', json.dumps(receipt).encode())
            if host == 'native':
                self.put(directory / 'input.script', b'turbo on\n' + script)
                self.put(directory / 'run.log', b'exit: script quit after 3 frames')
            else:
                self.put(directory / 'run.log', b'script f=3 quit\n[wav closed: ok]')
            for tag in ('title', 'completed_map'):
                self.put(directory / (tag + '.wram.bin'), bytes(0x20000))

    def put(self, path, data):
        path = self.root / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def test_final_state_is_the_last_dump_command(self):
        routes.main(self.output)
        result = json.loads(self.output.read_text())['routes']['case']
        self.assertEqual(result['tags'], ['title', 'completed_map'])
        for host in self.hosts:
            self.assertEqual(result['final'][host]['tag'], 'completed_map')

    def test_mismatch_at_final_dump_fails_even_when_title_matches(self):
        body = bytearray(0x20000)
        body[routes.KEY_BYTES['events']] = 1
        self.put(self.hosts['native'] / 'completed_map.wram.bin', body)
        with self.assertRaisesRegex(ValueError, 'final key variable differs'):
            routes.main(self.output)
        self.assertFalse(self.output.exists())

    def test_truncated_scripts_and_missing_pair_are_rejected(self):
        native = self.hosts['native']
        self.put(native / 'run.log', b'TIMEOUT')
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            routes.main(self.output)
        for directory in self.hosts.values():
            (directory / 'completed_map.wram.bin').unlink()
        with self.assertRaisesRegex(ValueError, 'missing .*completed_map'):
            routes.main(self.output)
        self.assertFalse(self.output.exists())
