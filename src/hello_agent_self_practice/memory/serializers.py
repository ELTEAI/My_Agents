"""Helpers for compact memory serialization."""

from __future__ import annotations

import json
from typing import Any


def compact_json(value: Any, max_chars: int = 1200) -> str:
    text = json.dumps(value, ensure_ascii=False, indent=2)
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 20] + "\n...<truncated>"

