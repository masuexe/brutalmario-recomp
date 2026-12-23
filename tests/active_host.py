"""Run the active product with private settings, mods, key bindings and saves."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

from host_launch import host_command, host_environment, host_path, pack_environment
from restoration_targets import ACTIVE_PRODUCT, RESTORATIONS

TARGET = ACTIVE_PRODUCT
BINARY = ROOT / "local/build" / TARGET / RESTORATIONS[TARGET]["binary"]
WINDOWS_BINARY = ROOT / "local/build-windows" / TARGET / (BINARY.name + ".exe")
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
    platform: str = "linux",
    config_text: str | None = None,
    timeout: int = 180,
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
    if config_text is None:
        config_text = (ROOT / "recomp/m1-config.ini").read_text(encoding="utf-8")
    if widescreen_cfg:
        config_text = config_text.replace("Widescreen=0", "Widescreen=1")
    cfg_path.write_text(config_text, encoding="utf-8")

    script_path = session_dir / "input.script"
    script_path.write_text(script_text, encoding="utf-8")

    settings = {"SNESRECOMP_SEPARATE_ECHO": "1"}
    if capture_pixels:
        ws_dir = session_dir / "ws_dumps"
        ws_dir.mkdir()
        settings["BM_WS_DUMP_DIR"] = host_path(ws_dir, platform)
    if extra_env:
        settings.update(extra_env)
    env = host_environment(platform, pack_environment(TARGET, platform),
                           dump_dir=session_dir, settings=settings)

    # The host reads or creates keybinds.ini next to the executable.
    source = {"linux": BINARY, "windows": WINDOWS_BINARY}[platform]
    binary = session_dir / source.name
    shutil.copy2(source, binary)
    if platform == "windows":
        binary.chmod(0o755)
    cmd = host_command(platform, binary, config=cfg_path, rom=ROM_PATH, script=script_path)
    receipt = {
        "target": TARGET,
        "platform": platform,
        "command": cmd,
        "sha256": {f.name: hashlib.sha256(f.read_bytes()).hexdigest()
                   for f in (ROM_PATH, binary, script_path, cfg_path)},
        "settings": extra_env or {},
    }
    if seed_save is not None:
        receipt["sha256"]["save.srm"] = hashlib.sha256((session_dir / "saves/save.srm").read_bytes()).hexdigest()
    (session_dir / "receipt.json").write_text(json.dumps(receipt, indent=2))
    try:
        proc = subprocess.run(cmd, cwd=session_dir, env=env, stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, timeout=timeout)
    finally:
        binary.unlink()
    (session_dir / "run.log").write_text(proc.stdout + "\n" + proc.stderr, encoding="utf-8")
    log = proc.stdout + proc.stderr
    if "exit: script quit" not in log or "until timed out" in log:
        raise AssertionError(log[-1200:])
    return proc, session_dir


def run_with_release_config(
    session_dir: Path,
    script_text: str,
    *,
    seed_save: Path | None = None,
    apu_dump: Path | None = None,
    language: str | None = "en",
    timeout: int = 90,
) -> str:
    """Run a Linux release probe and return the recorded input digest."""
    from package_public_beta import format_config_ini
    from sprite_replay import outputs

    settings = {"BM_LANG": language} if language is not None else {}
    if apu_dump is not None:
        settings["M1_APU_DUMP"] = str(apu_dump)
    proc, session = run_session(
        session_dir, script_text, config_text=format_config_ini("linux"), extra_env=settings,
        seed_save=seed_save, capture_pixels=False, timeout=timeout,
    )
    if proc.returncode:
        raise AssertionError(f"{session}: host exited with {proc.returncode}\n{proc.stderr[-1000:]}")
    script = (session / "input.script").read_bytes()
    outputs(session, script)
    return hashlib.sha256(script).hexdigest()
