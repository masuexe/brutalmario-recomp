"""Build standalone tests against the materialized desktop runtime."""
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def sdl_cflags() -> list[str]:
  return subprocess.check_output(["sdl2-config", "--cflags"], text=True).split()


def runtime_include_flags() -> list[str]:
  return [
      f"-I{ROOT / 'local/runtime/runner/src/desktop'}",
      f"-I{ROOT / 'local/runtime/runner/src'}",
      f"-I{ROOT / 'local/upstream/snesrecomp/runner/src/desktop'}",
      f"-I{ROOT / 'local/upstream/snesrecomp/runner/src'}",
      f"-I{ROOT / 'local/upstream/snesrecomp/runner/third_party'}",
  ]


def build_host_test(harness: Path, exe: Path, *, language: bool = False) -> None:
  upstream = ROOT / "local/upstream/snesrecomp/runner/src"
  sdl_libs = subprocess.check_output(["sdl2-config", "--libs"], text=True).split()
  cmd = [
      "gcc", "-O2", "-std=c11", "-D_POSIX_C_SOURCE=200809L", *runtime_include_flags(), *sdl_cflags(),
      f"-I{harness.parent}", f"-I{ROOT / 'recomp'}",
      harness, ROOT / "tests/host_test_stubs.c",
      ROOT / "local/runtime/runner/src/desktop/mmx_config.c",
      upstream / "util.c", upstream / "sha256.c", upstream / "snes_overlay_draw.c",
  ]
  if language:
    cmd.extend(["-DBM_LANG_R47_SUPPORT", ROOT / "recomp/native_seven.c"])
  subprocess.run([*cmd, *sdl_libs, "-o", exe], check=True)
