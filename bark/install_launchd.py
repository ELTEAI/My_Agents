#!/usr/bin/env python3
"""Install or remove a macOS launchd job for daily Bark weather pushes."""

from __future__ import annotations

import argparse
import os
import plistlib
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = PROJECT_ROOT / "bark" / "push_daily_weather.py"
LOG_DIR = PROJECT_ROOT / "bark" / "logs"
LABEL = "com.hello-agent-self-practice.daily-weather-bark"
PLIST_PATH = Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"


def build_plist(run_at_load: bool = False) -> Dict[str, Any]:
    return {
        "Label": LABEL,
        "ProgramArguments": [sys.executable, str(SCRIPT_PATH)],
        "WorkingDirectory": str(PROJECT_ROOT),
        "StartCalendarInterval": {"Hour": 7, "Minute": 0},
        "RunAtLoad": run_at_load,
        "StandardOutPath": str(LOG_DIR / "daily_weather.out.log"),
        "StandardErrorPath": str(LOG_DIR / "daily_weather.err.log"),
    }


def write_plist(run_at_load: bool = False) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    PLIST_PATH.parent.mkdir(parents=True, exist_ok=True)
    with PLIST_PATH.open("wb") as f:
        plistlib.dump(build_plist(run_at_load=run_at_load), f)


def load_job() -> None:
    subprocess.run(["launchctl", "unload", str(PLIST_PATH)], check=False)
    subprocess.run(["launchctl", "load", str(PLIST_PATH)], check=True)


def uninstall_job() -> None:
    subprocess.run(["launchctl", "unload", str(PLIST_PATH)], check=False)
    if PLIST_PATH.exists():
        PLIST_PATH.unlink()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Install a 07:00 daily Bark weather launchd job.")
    parser.add_argument("--write-only", action="store_true", help="Only write the plist file; do not load it.")
    parser.add_argument("--run-at-load", action="store_true", help="Also run once when the launchd job is loaded.")
    parser.add_argument("--uninstall", action="store_true", help="Unload and remove the launchd job.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.uninstall:
        uninstall_job()
        print(f"removed {PLIST_PATH}")
        return 0

    write_plist(run_at_load=args.run_at_load)
    if not args.write_only:
        load_job()
    print(f"installed {PLIST_PATH}")
    print("schedule: every day at 07:00 local time")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

