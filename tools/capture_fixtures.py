"""Locate historical test inputs without replacing the original captures."""
from pathlib import Path
import re

LOCAL = Path(__file__).resolve().parents[1] / 'local'


def capture_dir(name):
    recovered = LOCAL / 'recovered-captures' / name
    return recovered if recovered.is_dir() else LOCAL / 'captures' / name


def bank_counts(log_text: str, bank: str) -> tuple[int, int]:
    match = re.search(
        rf"\[native-seven\] bank={re.escape(bank)} resolutions=(\d+) executed_page_instructions=(\d+)",
        log_text,
    )
    if match is None:
        raise AssertionError(f"missing bank={bank} summary line in run.log")
    return int(match.group(1)), int(match.group(2))
