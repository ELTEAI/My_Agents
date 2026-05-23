#!/usr/bin/env python3
"""Send an immediate Bark test push."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC = PROJECT_ROOT / "src"
for path in (PROJECT_ROOT, SRC):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from bark.bark_client import BarkConfigurationError, push_bark
from bark.daily_weather_advice import build_daily_weather_advice


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Send a Bark test push now.")
    parser.add_argument("--message", default="", help="Custom test message body.")
    parser.add_argument("--title", default="Bark 测试推送", help="Custom test title.")
    parser.add_argument("--daily-weather", action="store_true", help="Send the real daily weather advice now.")
    parser.add_argument("--city", help="Override IP-based city detection when --daily-weather is used.")
    parser.add_argument("--ip", help="Lookup a specific IP when --daily-weather is used.")
    parser.add_argument("--dry-run", action="store_true", help="Print the request payload without sending.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if args.daily_weather:
        advice = build_daily_weather_advice(ip=args.ip, city=args.city)
        title = advice["title"]
        subtitle = advice.get("subtitle", "")
        body = advice["body"]
    else:
        title = args.title
        subtitle = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        body = args.message or "这是一条来自 hello_agent_self_practice 的 Bark 测试推送。"

    try:
        result = push_bark(title=title, subtitle=subtitle, body=body, dry_run=args.dry_run)
    except BarkConfigurationError as exc:
        result = {"error": str(exc), "error_type": "bark_configuration"}

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if "error" in result else 0


if __name__ == "__main__":
    raise SystemExit(main())

