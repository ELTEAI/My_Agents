"""Google Maps Routes API tool."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ..config import get_env_value, load_env_file


ROUTES_ENDPOINT = "https://routes.googleapis.com/directions/v2:computeRoutes"
FIELD_MASK = ",".join(
    [
        "routes.duration",
        "routes.staticDuration",
        "routes.distanceMeters",
        "routes.description",
        "routes.warnings",
        "routes.localizedValues",
        "routes.legs.distanceMeters",
        "routes.legs.duration",
        "routes.legs.staticDuration",
        "routes.legs.localizedValues",
        "routes.legs.steps.distanceMeters",
        "routes.legs.steps.staticDuration",
        "routes.legs.steps.navigationInstruction.instructions",
        "routes.legs.steps.travelMode",
        "routes.polyline.encodedPolyline",
        "geocodingResults",
        "fallbackInfo",
    ]
)

TRAVEL_MODE_ALIASES = {
    "drive": "DRIVE",
    "driving": "DRIVE",
    "car": "DRIVE",
    "开车": "DRIVE",
    "驾车": "DRIVE",
    "walk": "WALK",
    "walking": "WALK",
    "步行": "WALK",
    "bike": "BICYCLE",
    "bicycle": "BICYCLE",
    "cycling": "BICYCLE",
    "骑车": "BICYCLE",
    "自行车": "BICYCLE",
    "transit": "TRANSIT",
    "bus": "TRANSIT",
    "公交": "TRANSIT",
    "公共交通": "TRANSIT",
    "地铁": "TRANSIT",
    "two_wheeler": "TWO_WHEELER",
    "motorcycle": "TWO_WHEELER",
    "摩托车": "TWO_WHEELER",
}


def _google_maps_config_error(field: str, message: str) -> Dict[str, Any]:
    return {
        "error": message,
        "error_type": "google_maps_configuration",
        "missing": field,
        "likely_fix": (
            "在 .env 中配置 google_maps_api_key，并确认 Google Cloud 项目已启用 Routes API。"
            "本项目从本地 Python 进程调用 REST API；如果 API key 设置了应用限制，请使用“无”或“IP 地址”限制，"
            "不要使用网站 HTTP referrer、Android 或 iOS 限制。"
        ),
    }


def _get_google_maps_api_key() -> str:
    load_env_file()
    return get_env_value("google_maps_api_key", "GOOGLE_MAPS_API_KEY").strip()


def _redact_key(api_key: str) -> str:
    if not api_key:
        return ""
    if len(api_key) <= 8:
        return "*" * len(api_key)
    return f"{api_key[:4]}...{api_key[-4:]}"


def _normalize_travel_mode(travel_mode: str) -> str:
    raw = (travel_mode or "DRIVE").strip()
    normalized = TRAVEL_MODE_ALIASES.get(raw.lower(), raw.upper())
    allowed = {"DRIVE", "WALK", "BICYCLE", "TRANSIT", "TWO_WHEELER"}
    return normalized if normalized in allowed else "DRIVE"


def _duration_seconds(value: Optional[str]) -> Optional[int]:
    if not value:
        return None
    match = re.fullmatch(r"(\d+(?:\.\d+)?)s", value)
    if not match:
        return None
    return round(float(match.group(1)))


def _localized_text(value: Dict[str, Any], key: str) -> Optional[str]:
    item = value.get("localizedValues", {}).get(key, {})
    return item.get("text")


def _waypoint(location: str) -> Dict[str, Any]:
    value = location.strip()
    if not value:
        return {"address": value}
    if value.lower().startswith("place_id:"):
        return {"placeId": value.split(":", 1)[1].strip()}

    coordinate_match = re.fullmatch(r"\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*", value)
    if coordinate_match:
        return {
            "location": {
                "latLng": {
                    "latitude": float(coordinate_match.group(1)),
                    "longitude": float(coordinate_match.group(2)),
                }
            }
        }
    return {"address": value}


def _post_json(payload: Dict[str, Any], timeout: int = 20) -> Dict[str, Any]:
    api_key = _get_google_maps_api_key()
    if not api_key:
        return _google_maps_config_error("google_maps_api_key", "google_maps_api_key is not configured")

    request = urllib.request.Request(
        ROUTES_ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "X-Goog-Api-Key": api_key,
            "X-Goog-FieldMask": FIELD_MASK,
            "User-Agent": "hello-agent-self-practice/0.1",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        try:
            raw = exc.read().decode("utf-8")
            body = json.loads(raw) if raw else {}
        except Exception:
            body = {}
        result = {
            "error": f"Google Maps Routes API request failed with HTTP {exc.code}",
            "error_type": "google_maps_http_error",
            "status": exc.code,
            "detail": body.get("error", {}).get("message") or str(exc),
            "raw": body,
        }
        if exc.code == 403:
            result["likely_fix"] = (
                "截图里的 API 限制包含 Routes API 是必要条件，但还不够。请继续检查："
                "1. Google Cloud 项目已启用结算；"
                "2. API key 的“应用限制”适合本地 Python/服务端调用，推荐临时设为“无”，或设为当前公网 IP 地址，"
                "不要设为网站 HTTP referrer、Android 或 iOS；"
                "3. .env 中的 google_maps_api_key 确实是截图里的同一个 key；"
                "4. Routes API 是在同一个 Google Cloud 项目中启用的。"
            )
        elif exc.code == 401:
            result["likely_fix"] = "认证失败，请检查 google_maps_api_key 是否复制完整、是否被删除或禁用。"
        return result
    except urllib.error.URLError as exc:
        return {
            "error": f"Google Maps Routes API request failed: {exc.reason}",
            "error_type": "google_maps_network_error",
        }


def _normalize_route(route: Dict[str, Any], index: int) -> Dict[str, Any]:
    legs = []
    for leg in route.get("legs", []):
        steps = []
        for step in leg.get("steps", []):
            steps.append(
                {
                    "distance_meters": step.get("distanceMeters"),
                    "duration_seconds": _duration_seconds(step.get("staticDuration")),
                    "instruction": step.get("navigationInstruction", {}).get("instructions"),
                    "travel_mode": step.get("travelMode"),
                }
            )
        legs.append(
            {
                "distance_meters": leg.get("distanceMeters"),
                "distance_text": _localized_text(leg, "distance"),
                "duration_seconds": _duration_seconds(leg.get("duration")),
                "duration_text": _localized_text(leg, "duration"),
                "static_duration_seconds": _duration_seconds(leg.get("staticDuration")),
                "steps": steps,
            }
        )

    return {
        "index": index,
        "distance_meters": route.get("distanceMeters"),
        "distance_text": _localized_text(route, "distance"),
        "duration_seconds": _duration_seconds(route.get("duration")),
        "duration_text": _localized_text(route, "duration"),
        "static_duration_seconds": _duration_seconds(route.get("staticDuration")),
        "description": route.get("description"),
        "warnings": route.get("warnings", []),
        "polyline": route.get("polyline", {}).get("encodedPolyline"),
        "legs": legs,
    }


def plan_google_maps_route(
    origin: str,
    destination: str,
    travel_mode: str = "DRIVE",
    intermediates: Optional[List[str]] = None,
    avoid_tolls: bool = False,
    avoid_highways: bool = False,
    avoid_ferries: bool = False,
    compute_alternatives: bool = False,
    language_code: str = "zh-CN",
    region_code: Optional[str] = None,
    units: str = "METRIC",
    departure_time: Optional[str] = None,
    arrival_time: Optional[str] = None,
) -> Dict[str, Any]:
    """Plan a route with Google Maps Routes API."""
    if not origin.strip():
        return {"error": "origin is required"}
    if not destination.strip():
        return {"error": "destination is required"}

    mode = _normalize_travel_mode(travel_mode)
    payload: Dict[str, Any] = {
        "origin": _waypoint(origin),
        "destination": _waypoint(destination),
        "travelMode": mode,
        "computeAlternativeRoutes": bool(compute_alternatives),
        "languageCode": language_code,
        "units": units.upper() if units else "METRIC",
    }

    if intermediates:
        payload["intermediates"] = [_waypoint(item) for item in intermediates if item and item.strip()]
    if region_code:
        payload["regionCode"] = region_code
    if departure_time:
        payload["departureTime"] = departure_time
    if arrival_time:
        payload["arrivalTime"] = arrival_time

    if mode in {"DRIVE", "TWO_WHEELER"}:
        payload["routingPreference"] = "TRAFFIC_AWARE"
        payload["routeModifiers"] = {
            "avoidTolls": bool(avoid_tolls),
            "avoidHighways": bool(avoid_highways),
            "avoidFerries": bool(avoid_ferries),
        }

    data = _post_json(payload)
    if "error" in data:
        return data

    routes = data.get("routes", [])
    return {
        "source": "google_maps",
        "api": "routes_computeRoutes",
        "origin": origin,
        "destination": destination,
        "travel_mode": mode,
        "routes": [_normalize_route(route, index) for index, route in enumerate(routes)],
        "geocoding_results": data.get("geocodingResults", {}),
        "fallback_info": data.get("fallbackInfo"),
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }


def diagnose_google_maps_routes_api() -> Dict[str, Any]:
    """Run a small diagnostic Routes API request and return redacted details."""
    api_key = _get_google_maps_api_key()
    status: Dict[str, Any] = {
        "google_maps_api_key_loaded": bool(api_key),
        "google_maps_api_key_preview": _redact_key(api_key),
        "endpoint": ROUTES_ENDPOINT,
        "diagnostic_request": "Istanbul Airport -> Hagia Sophia, DRIVE",
        "notes": [
            "This command sends one Routes API request if a key is configured.",
            "If HTTP 403 persists with application restrictions set to None, check project billing and whether this exact key belongs to the project where Routes API is enabled.",
        ],
    }
    if not api_key:
        status["result"] = _google_maps_config_error("google_maps_api_key", "google_maps_api_key is not configured")
        return status

    status["result"] = plan_google_maps_route(
        origin="Istanbul Airport, Istanbul, Turkey",
        destination="Hagia Sophia, Istanbul, Turkey",
        travel_mode="DRIVE",
        region_code="tr",
        language_code="zh-CN",
    )
    return status
