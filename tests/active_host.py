"""Run the active product with private settings, mods, key bindings and saves."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import native_sprite_gap
from restoration_targets import ACTIVE_PRODUCT, RESTORATIONS

TARGET = ACTIVE_PRODUCT
BINARY = ROOT / "local/build" / TARGET / RESTORATIONS[TARGET]["binary"]
MODS_STAGE_SRC = ROOT / "local/build" / TARGET / "mods/preloaded"
ROM_PATH = ROOT / "local/restoration" / TARGET / "rom.sfc"


def run_session(
    session_dir: Path,
    script_text: str,
    *,
    widescreen_cfg: bool = False,
    extra_env: dict[str, str] | None = None,
    state_toml: str | None = None,
    mod_overrides: dict[tuple[str, str, str], bytes] | None = None,
    capture_pixels: bool = True,
    seed_save: Path | None = None,
) -> tuple[subprocess.CompletedProcess, Path]:
    session_dir.mkdir(parents=True)
    (session_dir / "saves").mkdir()
    if seed_save is not None:
        shutil.copyfile(seed_save, session_dir / "saves/save.srm")

    dst_mods = session_dir / "mods/preloaded"
    shutil.copytree(MODS_STAGE_SRC / "packages", dst_mods / "packages")
    if state_toml is not None:
        (dst_mods / "state.toml").write_text(state_toml, encoding="utf-8")
    if mod_overrides:
        for (pkg_id, pkg_ver, rel_name), payload in mod_overrides.items():
            ov_path = dst_mods / "packages" / pkg_id / pkg_ver / "overrides" / rel_name
            ov_path.parent.mkdir(parents=True, exist_ok=True)
            ov_path.write_bytes(payload)

    cfg_path = session_dir / "config.ini"
    cfg_text = (ROOT / "recomp/m1-config.ini").read_text(encoding="utf-8")
    if widescreen_cfg:
        cfg_text = cfg_text.replace("Widescreen=0", "Widescreen=1")
    cfg_path.write_text(cfg_text, encoding="utf-8")

    script_path = session_dir / "input.script"
    script_path.write_text(script_text, encoding="utf-8")

    env = {k: v for k, v in os.environ.items() if not k.startswith(("BM_", "SNESRECOMP_", "M1_"))}
    env.update(
        SDL_VIDEODRIVER="dummy",
        SDL_AUDIODRIVER="dummy",
        SNESRECOMP_REWIND="0",
        SNESRECOMP_DUMP_DIR=str(session_dir),
        SNESRECOMP_SEPARATE_ECHO="1",
        SNESRECOMP_APU_MASTER_CLOCK="1",
    )
    if capture_pixels:
        ws_dir = session_dir / "ws_dumps"
        ws_dir.mkdir(parents=True, exist_ok=True)
        env["BM_WS_DUMP_DIR"] = str(ws_dir)
    native_sprite_gap.environment(TARGET, env)
    if extra_env:
        env.update(extra_env)

    # The host reads or creates keybinds.ini next to the executable.
    binary = session_dir / BINARY.name
    shutil.copy2(BINARY, binary)
    cmd = [
        str(binary),
        "--no-launcher",
        "--config",
        str(cfg_path),
        "--script",
        str(script_path),
        "--rom",
        str(ROM_PATH),
    ]
    receipt = {
        "target": TARGET,
        "sha256": {f.name: hashlib.sha256(f.read_bytes()).hexdigest()
                   for f in (ROM_PATH, binary, script_path, cfg_path)},
        "settings": extra_env or {},
    }
    if seed_save is not None:
        receipt["sha256"]["save.srm"] = hashlib.sha256((session_dir / "saves/save.srm").read_bytes()).hexdigest()
    (session_dir / "receipt.json").write_text(json.dumps(receipt, indent=2))
    proc = subprocess.run(
        cmd,
        cwd=session_dir,
        env=env,
        capture_output=True,
        text=True,
        timeout=180,
    )
    binary.unlink()
    (session_dir / "run.log").write_text(proc.stdout + "\n" + proc.stderr, encoding="utf-8")
    log = proc.stdout + proc.stderr
    if "exit: script quit" not in log or "until timed out" in log:
        raise AssertionError(log[-1200:])
    return proc, session_dir
