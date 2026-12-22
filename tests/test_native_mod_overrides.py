"""Check backing bytes after both accepted and rejected r52 mod overrides."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import native_sprite_gap

RUNNER = ROOT / "local/upstream/snesrecomp/runner/src"
TARGET = "demo11-native-product-r52"
DATA = "BM_LANG_R47_DATA_PACK"
CODE = "BM_LANG_R47_CODE_PACK"

PROBE = r'''
#include "native_mods.c"
static uint8_t buf[BM_SEVEN_ROM_SIZE];
static Cart cart = {.rom = buf, .romSize = sizeof buf};
static Snes snes = {.cart = &cart};
Snes *g_snes = &snes;
uint8_t *bm_content_backing(uint8_t *rom, size_t size) { return buf; }
int snes_mod_register_presentation_plugin(const char *id, SNESModActivationCallback cb) { return 1; }
int snes_mod_register_activation_plugin(const char *id, SNESModActivationCallback cb) { return 1; }
int snes_mod_register_reset_callback(SNESModActivationCallback cb) { return 1; }
int snes_mod_runtime_plan_rows_c(SnesModPkgRow *out, int max) { return 0; }
int snes_mod_runtime_installed_rows_c(SnesModPkgRow *out, int max) { return 0; }
int snes_mod_runtime_package_root_c(const char *id, const char *ver, char *out, uint32_t cap) { return 0; }
int snes_mod_runtime_feature_enabled_c(const char *id, const char *feature) { return 0; }
int main(void) {
  memset(buf, 0x5a, sizeof buf);
  bm_mod_apply_pack_overrides();
  return fwrite(buf, 1, sizeof buf, stdout) != sizeof buf;
}
'''


@unittest.skipUnless(shutil.which("cc") and (RUNNER / "mod_runtime.h").is_file(), "needs native headers and cc")
class ModOverrideTests(unittest.TestCase):
    def test_only_exact_data_pack_can_change_its_declared_range(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            (work / "native_seven_manifest.h").write_text(native_sprite_gap.header(TARGET))
            (work / "probe.c").write_text(PROBE)
            subprocess.run(["cc", "-std=gnu11", "-I.", "-I", str(ROOT / "recomp"), "-I", str(RUNNER),
                            "probe.c", "-o", "probe"], cwd=work, check=True)
            packs = {p["variable"]: p for p in native_sprite_gap.packs(TARGET)}
            size = packs[DATA]["size"]
            offset = native_sprite_gap.lorom(int(packs[DATA]["address"], 16))
            (work / f"{CODE}.bin").write_bytes(bytes(packs[CODE]["size"]))
            env = {k: v for k, v in os.environ.items() if not k.startswith("BM_")}
            env["BM_MOD_OVERRIDES_DIR"] = directory
            stock = b"\x5a" * native_sprite_gap.settings(TARGET)[0]["output"]["size"]
            for count in (0, 1, size - 1, size + 1, 32769, size):
                with self.subTest(count=count):
                    (work / f"{DATA}.bin").write_bytes(bytes(count))
                    run = subprocess.run(["./probe"], cwd=work, env=env, capture_output=True, check=True)
                    expected = bytearray(stock)
                    if count == size:
                        expected[offset:offset + size] = bytes(size)
                    self.assertTrue(run.stdout == expected, run.stderr.decode())
