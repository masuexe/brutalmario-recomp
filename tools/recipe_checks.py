"""Validation and immutable JSON outputs for historical restoration tools."""
import argparse
import json
from pathlib import Path

from prepare_rom import write_new_or_verify


def require(condition, message):
    if not condition:
        raise ValueError(message)


def write_recipe(root, cfg):
    path = root / 'config/restorations' / (cfg['id'] + '.json')
    write_new_or_verify(path, (json.dumps(cfg, separators=(', ', ': ')) + '\n').encode())


def write_report(path, report):
    write_new_or_verify(path, (json.dumps(report, indent=2) + '\n').encode())


def report_cli(main):
    """Keep the default path for callers that run several checks in process."""
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, help='write to a fresh report path')
    args = parser.parse_args()
    if args.output is None:
        main()
    else:
        main(output=args.output)
