"""Exercise capture reuse without any installed native builds."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import qualify_gap_regression as gap
from sprite_replay import dump_tags, fixture, outputs


class GapRegressionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.route = 'demo11-s004-entry'
        self.hosts = {gap.BASE: {'binary': 'base'}, gap.GAP: {'binary': 'gap'}}
        self.enterContext(patch.object(gap, 'native_host', side_effect=self.hosts.get))
        self.path, self.script, _ = gap.route_script(self.route)
        for target in self.hosts:
            directory = self.root / target / self.route
            directory.mkdir(parents=True)
            (directory / 'input.script').write_bytes(self.script)
            (directory / 'run.log').write_text(
                'script f=100 dump s004 ok\nscript f=100 quit\n[host] exit: script quit\n')
            body = bytearray(131072)
            body[0x100], body[0x10B] = 0x14, 4
            (directory / 's004.wram.bin').write_bytes(body)
            self.record(target)
        self.directory = self.root / gap.GAP / self.route
        self.dump = self.directory / 's004.wram.bin'

    def record(self, target):
        directory = self.root / target / self.route
        receipt = fixture(target, self.hosts[target], self.path, self.script)
        receipt['outputs'] = outputs(directory, self.script)
        (directory / 'receipt.json').write_text(json.dumps(receipt))

    def test_existing_directory_requires_the_matching_receipt(self):
        with patch.object(gap, 'capture') as run:
            self.assertEqual(gap.compare(self.root, self.route, self.hosts, create=True)['equal'], 1)
            self.hosts[gap.GAP]['binary'] = 'different'
            with self.assertRaisesRegex(ValueError, 'receipt differs'):
                gap.compare(self.root, self.route, self.hosts, create=True)
            (self.directory / 'receipt.json').unlink()
            with self.assertRaises(FileNotFoundError):
                gap.compare(self.root, self.route, self.hosts, create=True)
            run.assert_not_called()

    def test_matching_omissions_do_not_reduce_the_denominator(self):
        for target in self.hosts:
            (self.root / target / self.route / self.dump.name).unlink()
        with self.assertRaises(FileNotFoundError):
            gap.compare(self.root, self.route, self.hosts)

    def test_duplicate_and_empty_dump_lists_are_invalid(self):
        for script in (b'quit\n', b'dump point\ndump point\nquit\n'):
            with self.assertRaises(ValueError):
                dump_tags(script)

    def test_matching_bytes_in_the_wrong_room_do_not_pass(self):
        for target in self.hosts:
            (self.root / target / self.route / self.dump.name).write_bytes(bytes(131072))
            self.record(target)
        with self.assertRaisesRegex(ValueError, 'active room'):
            gap.compare(self.root, self.route, self.hosts)

    def test_extra_dump_or_incomplete_log_is_rejected(self):
        extra = self.directory / 'extra.wram.bin'
        extra.write_bytes(self.dump.read_bytes())
        with self.assertRaisesRegex(ValueError, 'unexpected WRAM'):
            gap.compare(self.root, self.route, self.hosts)
        extra.unlink()
        (self.directory / 'run.log').write_text('script f=90 quit\n[host] exit: script quit\n')
        self.record(gap.GAP)
        with self.assertRaisesRegex(ValueError, 'dump log'):
            gap.compare(self.root, self.route, self.hosts)

    def test_timeout_before_quit_is_not_clean_completion(self):
        (self.directory / 'run.log').write_text(
            'script f=95 until 00100 timed out after 90 frames\nscript f=100 quit\n')
        with self.assertRaisesRegex(ValueError, 'finish cleanly'):
            outputs(self.directory, self.script)

    def test_changed_bytes_and_stale_report_both_fail_check(self):
        routes = [self.route]
        output = gap.report_path(self.root, gap.GAP, routes)
        self.assertNotEqual(output, gap.report_path(self.root, gap.GAP, gap.ROUTES))
        output.write_text(json.dumps(gap.qualify(self.root, gap.GAP, routes)))
        gap.check(self.root, gap.GAP, routes)
        self.dump.write_bytes(b'x' + self.dump.read_bytes()[1:])
        self.record(gap.GAP)
        with self.assertRaisesRegex(ValueError, 'saved report'):
            gap.check(self.root, gap.GAP, routes)
        output.write_text(json.dumps(gap.qualify(self.root, gap.GAP, routes)))
        with self.assertRaisesRegex(ValueError, 'WRAM regression'):
            gap.check(self.root, gap.GAP, routes)
