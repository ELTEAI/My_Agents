"""IP lookup API tool."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any, Dict, Optional


def _get_json(url: str, timeout: int = 10) -> Dict[str, Any]:
    request = urllib.request.Request(url, headers={"User-Agent": "hello-agent-self-practice/0.1"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def get_ip_info(ip: Optional[str] = None) -> Dict[str, Any]:
    """Get approximate geolocation and network metadata for an IP address."""
    target = (ip or "").strip()
    encoded_ip = urllib.parse.quote(target, safe="") if target else ""
    fields = ",".join(
        [
            "status",
            "message",
            "query",
            "country",
            "regionName",
            "city",
            "lat",
            "lon",
            "timezone",
            "isp",
            "org",
            "as",
            "mobile",
            "proxy",
            "hosting",
        ]
    )
    url = f"http://ip-api.com/json/{encoded_ip}?fields={fields}&lang=zh-CN"
    data = _get_json(url)

    if data.get("status") != "success":
        return {
            "error": data.get("message", "IP lookup failed"),
            "query": target or "current public ip",
            "source": "ip-api.com",
        }

    return {
        "source": "ip-api.com",
        "ip": data.get("query"),
        "country": data.get("country"),
        "region": data.get("regionName"),
        "city": data.get("city"),
        "latitude": data.get("lat"),
        "longitude": data.get("lon"),
        "timezone": data.get("timezone"),
        "isp": data.get("isp"),
        "organization": data.get("org"),
        "as": data.get("as"),
        "mobile": data.get("mobile"),
        "proxy": data.get("proxy"),
        "hosting": data.get("hosting"),
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }

