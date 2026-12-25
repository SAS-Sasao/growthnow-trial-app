"""python -m growthnow_trial.jobs BT-14 [--delete-retained] / BT-10 / BT-16 <フォルダ>"""
from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

from ..adapter.bootstrap import AdapterSettings
from ..adapter.errors import StartupError
from . import run


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m growthnow_trial.jobs")
    parser.add_argument("job_id")
    parser.add_argument("folder", nargs="?", type=Path, help="BT-16 が読む CSV のフォルダ")
    parser.add_argument("--delete-retained", action="store_true",
                        help="承認の後に、保存期間を過ぎた操作記録も消す")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO)
    try:
        settings = AdapterSettings.from_env(os.environ)
    except StartupError as error:
        print(f"起動できない: {error}", file=sys.stderr)
        return 1
    return run(args.job_id, settings, delete_retained=args.delete_retained, files=args.folder)


if __name__ == "__main__":
    sys.exit(main())
