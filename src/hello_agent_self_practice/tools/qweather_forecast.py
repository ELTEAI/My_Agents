"""QWeather daily forecast API tool."""

from __future__ import annotations

import gzip
import json
import os
import re
import urllib.parse
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from ..config import get_env_value, load_env_file


DAY_PATHS = (3, 7, 10, 15, 30)
LEGACY_SHARED_HOSTS = {"api.qweather.com", "devapi.qweather.com", "geoapi.qweather.com"}


def _get_qweather_config() -> tuple[str, str]:
    load_env_file()
    api_key = get_env_value("qweather_api_key", "QWEATHER_API_KEY").strip()
    host = get_env_value("qweather_api_host", "QWEATHER_API_HOST").strip()
    host = host.removeprefix("https://").removeprefix("http://").strip("/")
    return api_key, host


def _qweather_config_error(field: str, message: str) -> Dict[str, Any]:
    return {
        "error": message,
        "error_type": "qweather_configuration",
        "missing": field,
        "likely_fix": (
            "在 QWeather Console -> Settings 查看你的专属 API Host，并在 .env 中配置 "
            "qweather_api_host=你的专属域名.qweatherapi.com；同时确认 qweather_api_key 属于同一个项目。"
        ),
    }


def _decode_http_error_body(error: urllib.error.HTTPError) -> Dict[str, Any]:
    try:
        payload = error.read()
        if error.headers.get("Content-Encoding", "").lower() == "gzip":
            payload = gzip.decompress(payload)
        if payload:
            decoded = json.loads(payload.decode("utf-8"))
            return decoded if isinstance(decoded, dict) else {"raw": decoded}
    except Exception:
        pass
    return {}


def _http_error_response(error: urllib.error.HTTPError, path: str) -> Dict[str, Any]:
    body = _decode_http_error_body(error)
    detail = body.get("error", {}).get("detail") or body.get("message") or str(error)
    result = {
        "error": f"QWeather request failed with HTTP {error.code}",
        "error_type": "qweather_http_error",
        "status": error.code,
        "detail": detail,
        "path": path,
        "raw": body,
    }
    if error.code == 403:
        result["likely_fix"] = (
            "HTTP 403 常见原因是 API Host 不正确、账号无可用额度、权限不足或安全限制。"
            "请优先检查 .env 中 qweather_api_host 是否为 QWeather Console -> Settings 里的专属 API Host，"
            "不要使用 devapi.qweather.com 等旧共享域名。"
        )
    elif error.code == 401:
        result["likely_fix"] = "认证失败，请检查 qweather_api_key 是否正确且属于当前 API Host 对应项目。"
    return result


def _get_json(path: str, params: Dict[str, Any], timeout: int = 15) -> Dict[str, Any]:
    api_key, host = _get_qweather_config()
    if not api_key:
        return _qweather_config_error("qweather_api_key", "qweather_api_key is not configured")
    if not host:
        return _qweather_config_error("qweather_api_host", "qweather_api_host is not configured")
    if host in LEGACY_SHARED_HOSTS:
        return _qweather_config_error(
            "qweather_api_host",
            f"{host} is a legacy shared QWeather host; configure your dedicated API Host instead",
        )

    query = urllib.parse.urlencode({key: value for key, value in params.items() if value not in (None, "")})
    url = f"https://{host}{path}?{query}"
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
            "User-Agent": "hello-agent-self-practice/0.1",
            "X-QW-Api-Key": api_key,
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = response.read()
            if response.headers.get("Content-Encoding", "").lower() == "gzip":
                payload = gzip.decompress(payload)
            return json.loads(payload.decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return _http_error_response(exc, path)
    except urllib.error.URLError as exc:
        return {
            "error": f"QWeather request failed: {exc.reason}",
            "error_type": "qweather_network_error",
            "path": path,
        }


def _forecast_days(days: int | str) -> str:
    if isinstance(days, str):
        normalized = days.strip().lower()
        if normalized in {"3d", "7d", "10d", "15d", "30d"}:
            return normalized
        if normalized.endswith("天"):
            normalized = normalized[:-1]
        try:
            days = int(normalized)
        except ValueError:
            return "3d"

    for candidate in DAY_PATHS:
        if int(days) <= candidate:
            return f"{candidate}d"
    return "30d"


def _looks_like_location_id_or_coordinate(location: str) -> bool:
    if re.fullmatch(r"\d{6,12}", location):
        return True
    return bool(re.fullmatch(r"-?\d+(\.\d+)?,-?\d+(\.\d+)?", location))


def _lookup_location(city: str, adm: Optional[str], country_range: Optional[str], lang: str) -> Dict[str, Any]:
    if _looks_like_location_id_or_coordinate(city):
        return {"id": city, "name": city}

    data = _get_json(
        "/geo/v2/city/lookup",
        {
            "location": city,
            "adm": adm,
            "range": country_range,
            "number": 1,
            "lang": lang,
        },
    )
    if "error" in data:
        return data
    if data.get("code") != "200":
        return {"error": f"QWeather city lookup failed with code {data.get('code')}", "raw": data}

    locations = data.get("location") or []
    if not locations:
        return {"error": f"QWeather city lookup returned no location for {city}"}
    return locations[0]


def get_qweather_forecast(
    city: str,
    days: int | str = 3,
    adm: Optional[str] = None,
    country_range: Optional[str] = None,
    lang: str = "zh",
    unit: str = "m",
) -> Dict[str, Any]:
    """Get QWeather daily forecast for a city or LocationID."""
    city = city.strip()
    if not city:
        return {"error": "city is required"}

    day_path = _forecast_days(days)
    location = _lookup_location(city=city, adm=adm, country_range=country_range, lang=lang)
    if "error" in location:
        return location

    data = _get_json(
        f"/v7/weather/{day_path}",
        {
            "location": location["id"],
            "lang": lang,
            "unit": unit,
        },
    )
    if "error" in data:
        return data
    if data.get("code") != "200":
        return {"error": f"QWeather daily forecast failed with code {data.get('code')}", "location": location, "raw": data}

    daily = []
    for item in data.get("daily", []):
        daily.append(
            {
                "date": item.get("fxDate"),
                "temp_max": item.get("tempMax"),
                "temp_min": item.get("tempMin"),
                "text_day": item.get("textDay"),
                "text_night": item.get("textNight"),
                "wind_dir_day": item.get("windDirDay"),
                "wind_scale_day": item.get("windScaleDay"),
                "wind_speed_day": item.get("windSpeedDay"),
                "wind_dir_night": item.get("windDirNight"),
                "wind_scale_night": item.get("windScaleNight"),
                "wind_speed_night": item.get("windSpeedNight"),
                "humidity": item.get("humidity"),
                "precip": item.get("precip"),
                "pressure": item.get("pressure"),
                "visibility": item.get("vis"),
                "uv_index": item.get("uvIndex"),
                "sunrise": item.get("sunrise"),
                "sunset": item.get("sunset"),
                "moon_phase": item.get("moonPhase"),
            }
        )

    return {
        "source": "qweather",
        "api": "daily_forecast",
        "location": location,
        "requested_city": city,
        "requested_days": day_path,
        "update_time": data.get("updateTime"),
        "fx_link": data.get("fxLink"),
        "daily": daily,
        "refer": data.get("refer", {}),
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }
