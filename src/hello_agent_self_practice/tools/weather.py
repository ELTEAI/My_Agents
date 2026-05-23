"""Weather API tool."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any, Dict, Optional


WEATHER_CODE_TEXT = {
    0: "晴朗",
    1: "大体晴朗",
    2: "局部多云",
    3: "阴天",
    45: "雾",
    48: "雾凇",
    51: "小毛毛雨",
    53: "中等毛毛雨",
    55: "大毛毛雨",
    61: "小雨",
    63: "中雨",
    65: "大雨",
    71: "小雪",
    73: "中雪",
    75: "大雪",
    80: "小阵雨",
    81: "中等阵雨",
    82: "强阵雨",
    95: "雷暴",
    96: "雷暴伴小冰雹",
    99: "雷暴伴大冰雹",
}


def _get_json(url: str, timeout: int = 12) -> Dict[str, Any]:
    request = urllib.request.Request(url, headers={"User-Agent": "hello-agent-self-practice/0.1"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def _geocode_city(city: str, country: Optional[str] = None) -> Dict[str, Any]:
    query = urllib.parse.urlencode(
        {
            "name": city,
            "count": 1,
            "language": "zh",
            "format": "json",
        }
    )
    url = f"https://geocoding-api.open-meteo.com/v1/search?{query}"
    data = _get_json(url)
    results = data.get("results") or []
    if not results:
        return {"error": f"未找到城市：{city}"}

    match = results[0]
    if country and country.lower() not in str(match.get("country", "")).lower():
        return {"error": f"找到城市 {city}，但国家不匹配：{match.get('country')}"}

    return {
        "name": match.get("name", city),
        "country": match.get("country", ""),
        "admin1": match.get("admin1", ""),
        "latitude": match.get("latitude"),
        "longitude": match.get("longitude"),
        "timezone": match.get("timezone", "auto"),
    }


def get_weather(city: str, country: Optional[str] = None) -> Dict[str, Any]:
    """Get current weather for a city using Open-Meteo public APIs."""
    city = city.strip()
    if not city:
        return {"error": "city is required"}

    location = _geocode_city(city, country)
    if "error" in location:
        return location

    params = urllib.parse.urlencode(
        {
            "latitude": location["latitude"],
            "longitude": location["longitude"],
            "current": ",".join(
                [
                    "temperature_2m",
                    "relative_humidity_2m",
                    "apparent_temperature",
                    "is_day",
                    "precipitation",
                    "rain",
                    "snowfall",
                    "weather_code",
                    "wind_speed_10m",
                    "wind_gusts_10m",
                ]
            ),
            "timezone": location["timezone"] or "auto",
        }
    )
    data = _get_json(f"https://api.open-meteo.com/v1/forecast?{params}")
    current = data.get("current") or {}
    code = current.get("weather_code")

    return {
        "source": "open-meteo",
        "location": location,
        "current": {
            "time": current.get("time"),
            "temperature_c": current.get("temperature_2m"),
            "feels_like_c": current.get("apparent_temperature"),
            "humidity_percent": current.get("relative_humidity_2m"),
            "precipitation_mm": current.get("precipitation"),
            "rain_mm": current.get("rain"),
            "snowfall_cm": current.get("snowfall"),
            "weather_code": code,
            "condition": WEATHER_CODE_TEXT.get(code, "未知天气"),
            "wind_speed_kmh": current.get("wind_speed_10m"),
            "wind_gusts_kmh": current.get("wind_gusts_10m"),
            "is_day": bool(current.get("is_day", 1)),
        },
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }

