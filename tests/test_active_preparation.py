"""The active release must be reproducible without a historical checkout."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import build_smw_delta as delta
import native_preflight
import prepare_product
from restoration_targets import ACTIVE_PRODUCT


class ActivePreparationTests(unittest.TestCase):
    def test_history_is_opt_in(self):
        with patch.object(native_preflight, "catalog", side_effect=AssertionError):
            with tempfile.TemporaryDirectory() as tmp:
                missing = Path(tmp) / "missing.smc"
                wrong = Path(tmp) / "wrong.bmpatch"
                wrong.write_bytes(b"bad")
                report = native_preflight.inspect(ACTIVE_PRODUCT, "prepare", base_rom=missing, patch=wrong)
                self.assertEqual(report["steps"], [ACTIVE_PRODUCT])
                self.assertEqual(len(report["issues"]), 2)
                self.assertIn("missing.smc", report["issues"][0])
                self.assertIn("wrong.bmpatch", report["issues"][1])
        with self.assertRaisesRegex(ValueError, "without --from-target"):
            prepare_product.plan(ACTIVE_PRODUCT, "demo11-native-product-r51", patch=wrong)
        with self.assertRaisesRegex(ValueError, "require --stage prepare"):
            native_preflight.inspect(ACTIVE_PRODUCT, "build", patch=wrong)

    def test_differing_receipt_and_partial_destination_are_preserved(self):
        plan = prepare_product.plan(ACTIVE_PRODUCT)
        files = {"rom.sfc": b"test", "input-manifest.json": b"current"}
        with tempfile.TemporaryDirectory() as tmp, patch.object(plan, "decode", return_value=files):
            plan.directory = Path(tmp)
            rom = plan.directory / "rom.sfc"
            rom.write_bytes(files["rom.sfc"])
            receipt = plan.directory / "input-manifest.json"
            with self.assertRaisesRegex(ValueError, "incomplete"):
                plan.prepare()
            self.assertFalse(receipt.exists())
            receipt.write_bytes(b"earlier")
            with self.assertRaisesRegex(ValueError, "differing"):
                plan.prepare()
            self.assertEqual(receipt.read_bytes(), b"earlier")
            self.assertEqual(rom.read_bytes(), b"test")

    def test_interrupted_write_never_publishes_partial_target(self):
        plan = prepare_product.plan(ACTIVE_PRODUCT)
        with tempfile.TemporaryDirectory() as tmp, patch.object(plan, "decode", return_value={"rom.sfc": b"a"}):
            plan.directory = Path(tmp) / ACTIVE_PRODUCT
            with patch.object(Path, "write_bytes", side_effect=OSError("write failed")):
                with self.assertRaisesRegex(OSError, "write failed"):
                    plan.prepare()
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_clean_cli_replay_headered_base_and_no_overwrite(self):
        plan = prepare_product.plan(ACTIVE_PRODUCT)
        cart = ROOT / "local/upstream/snesrecomp/runner/src/snes/cart.c"
        if not all(p.is_file() for p in (cart, plan.base, plan.patch)):
            self.skipTest("requires the active patch, base and pinned cartridge source")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("tools", "config", "recomp", "patches"):
                shutil.copytree(ROOT / name, root / name, ignore=shutil.ignore_patterns(
                    "__pycache__", "product_history.py", "product_language.py",
                    "product_exgfx.py", "product_intro.py", "product_music.py",
                    "prepare_product_r*.py", "restorations", "targets"))
            for src in (cart, ROOT / "config/restorations" / f"{ACTIVE_PRODUCT}.json",
                        ROOT / "recomp/targets" / ACTIVE_PRODUCT / "symbols.toml"):
                dest = root / src.relative_to(ROOT)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dest)

            base = root / "base.smc"
            base.write_bytes(bytes(512) + delta.normalize_base_rom(plan.base.read_bytes()))
            bmpt = root / "input.bmpatch"
            payload = plan.patch.read_bytes()
            bmpt.write_bytes(payload)
            out = root / "local/restoration" / ACTIVE_PRODUCT

            def run(tool, *options):
                return subprocess.run([sys.executable, "-B", "-O", f"tools/{tool}.py", *options,
                                       "--base-rom", str(base), "--patch", str(bmpt)],
                                      cwd=root, capture_output=True, text=True)

            audit = run("native_preflight", "--stage", "prepare", "--json")
            self.assertEqual(audit.returncode, 0, audit.stdout + audit.stderr)
            self.assertEqual(len(json.loads(audit.stdout)["files"]), 2)
            self.assertFalse(out.parent.exists())
            bmpt.write_bytes(payload[:-1] + bytes([payload[-1] ^ 1]))
            self.assertNotEqual(run("prepare_product").returncode, 0)
            self.assertFalse(out.parent.exists())
            bmpt.write_bytes(payload)
            result = run("prepare_product")
            self.assertEqual(result.returncode, 0, result.stderr)
            receipt = json.loads((out / "input-manifest.json").read_text())
            self.assertEqual(receipt["config"]["id"], ACTIVE_PRODUCT)
            self.assertEqual(len(list(out.iterdir())), 73)
            patched = delta.apply_patch_bytes(base.read_bytes(), payload)
            for name, data in patched.items():
                self.assertEqual((out / Path(name).name).read_bytes(), data)
            times = {p: p.stat().st_mtime_ns for p in out.iterdir()}
            self.assertEqual(run("prepare_product").returncode, 0)
            self.assertEqual(times, {p: p.stat().st_mtime_ns for p in out.iterdir()})
            changed = out / "music-pack.bin"
            changed.write_bytes(b"preserve")
            self.assertNotEqual(run("prepare_product").returncode, 0)
            self.assertEqual(changed.read_bytes(), b"preserve")
