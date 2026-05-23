#!/usr/bin/env python3
"""Push the daily IP-based weather advice to Bark."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
for path in (PROJECT_ROOT, SRC):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from bark.bark_client import BarkConfigurationError, push_bark
from bark.daily_weather_advice import build_daily_weather_advice


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Push daily weather advice through Bark.")
    parser.add_argument("--city", help="Override IP-based city detection.")
    parser.add_argument("--ip", help="Lookup a specific IP instead of the current public IP.")
    parser.add_argument("--dry-run", action="store_true", help="Build the notification but do not send it.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    advice = build_daily_weather_advice(ip=args.ip, city=args.city)

    try:
        result = push_bark(
            title=advice["title"],
            subtitle=advice.get("subtitle", ""),
            body=advice["body"],
            dry_run=args.dry_run,
        )
    except BarkConfigurationError as exc:
        result = {
            "error": str(exc),
            "error_type": "bark_configuration",
            "advice": {
                "title": advice.get("title"),
                "subtitle": advice.get("subtitle"),
                "body": advice.get("body"),
                "source": advice.get("source"),
            },
        }

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if "error" in result else 0


if __name__ == "__main__":
    raise SystemExit(main())

