"""Build daily weather advice from IP geolocation and weather tools."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

try:
    from zoneinfo import ZoneInfo
except Exception:  # pragma: no cover - Python always has zoneinfo in supported versions.
    ZoneInfo = None  # type: ignore[assignment]

from hello_agent_self_practice.tools.ip_lookup import get_ip_info
from hello_agent_self_practice.tools.qweather_forecast import get_qweather_forecast
from hello_agent_self_practice.tools.weather import get_weather


RAIN_WORDS = ("雨", "阵雨", "雷", "snow", "rain", "shower")
SNOW_WORDS = ("雪", "snow")


def _to_float(value: Any) -> Optional[float]:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _today_label(timezone_name: Optional[str]) -> str:
    if timezone_name and ZoneInfo is not None:
        try:
            return datetime.now(ZoneInfo(timezone_name)).strftime("%Y-%m-%d")
        except Exception:
            pass
    return datetime.now().strftime("%Y-%m-%d")


def _has_any(text: str, words: tuple[str, ...]) -> bool:
    lowered = text.lower()
    return any(word.lower() in lowered for word in words)


def _format_num(value: Any, suffix: str = "") -> str:
    if value in (None, ""):
        return "未知"
    return f"{value}{suffix}"


def _resolve_city(ip_info: Dict[str, Any], city: Optional[str]) -> Optional[str]:
    if city:
        return city.strip()
    for key in ("city", "region", "country"):
        value = str(ip_info.get(key) or "").strip()
        if value:
            return value
    return None


def _clothing_advice(temp_min: Optional[float], temp_max: Optional[float], condition: str) -> str:
    reference = temp_max if temp_max is not None else temp_min
    if reference is None:
        base = "穿衣按体感调整，出门前再确认实时温度。"
    elif reference < 5:
        base = "穿厚外套或羽绒服，注意头颈和手部保暖。"
    elif reference < 12:
        base = "穿厚外套或夹棉外套，里面搭配长袖。"
    elif reference < 20:
        base = "穿薄外套、卫衣或针织衫，早晚加一层更稳妥。"
    elif reference < 28:
        base = "穿轻薄长袖或短袖，早晚可备一件薄外套。"
    else:
        base = "穿透气短袖，注意补水和防晒。"

    if temp_min is not None and temp_max is not None and temp_max - temp_min >= 10:
        base += " 昼夜温差较大，建议分层穿。"
    if _has_any(condition, SNOW_WORDS):
        base += " 有降雪信号，鞋底防滑更重要。"
    return base


def _risk_advice(
    condition: str,
    precip: Optional[float],
    humidity: Optional[float],
    uv_index: Optional[float],
    wind_speed: Optional[float],
    wind_scale: str,
    visibility: Optional[float],
) -> List[str]:
    advice: List[str] = []
    if _has_any(condition, RAIN_WORDS) or (precip is not None and precip > 0):
        advice.append("带伞或轻便雨衣，路面湿滑时给通勤预留余量。")
    if uv_index is not None and uv_index >= 6:
        advice.append("紫外线偏强，外出建议防晒霜、帽子或墨镜。")
    if humidity is not None and humidity >= 85:
        advice.append("湿度较高，衣物选择更透气，电子设备注意防潮。")
    if wind_speed is not None and wind_speed >= 25:
        advice.append("风速偏大，避免使用不稳固的雨伞，骑行注意横风。")
    elif wind_scale and any(level in wind_scale for level in ("4", "5", "6", "7", "8", "9")):
        advice.append("风力偏明显，外套和随身物品要固定好。")
    if visibility is not None and visibility <= 5:
        advice.append("能见度偏低，驾车和过马路注意观察。")
    if not advice:
        advice.append("天气风险不高，按常规通勤节奏安排即可。")
    return advice


def _summarize_trend(daily: List[Dict[str, Any]]) -> str:
    chunks = []
    for item in daily[:3]:
        date = str(item.get("date") or "")[5:] or "日期未知"
        chunks.append(
            f"{date} {item.get('text_day') or item.get('text_night') or '未知'} "
            f"{_format_num(item.get('temp_min'), '°C')}-{_format_num(item.get('temp_max'), '°C')}"
        )
    return "；".join(chunks)


def _from_qweather(ip_info: Dict[str, Any], city: str, forecast: Dict[str, Any]) -> Dict[str, Any]:
    daily = forecast.get("daily") or []
    if not daily:
        return {
            "ok": False,
            "title": "天气建议生成失败",
            "subtitle": city,
            "body": "QWeather 返回成功，但没有 daily 预报数据。",
            "raw": forecast,
        }

    today = daily[0]
    condition = f"{today.get('text_day') or ''}/{today.get('text_night') or ''}".strip("/")
    temp_min = _to_float(today.get("temp_min"))
    temp_max = _to_float(today.get("temp_max"))
    precip = _to_float(today.get("precip"))
    humidity = _to_float(today.get("humidity"))
    uv_index = _to_float(today.get("uv_index"))
    wind_speed = _to_float(today.get("wind_speed_day"))
    visibility = _to_float(today.get("visibility"))

    advice = [
        _clothing_advice(temp_min=temp_min, temp_max=temp_max, condition=condition),
        *_risk_advice(
            condition=condition,
            precip=precip,
            humidity=humidity,
            uv_index=uv_index,
            wind_speed=wind_speed,
            wind_scale=str(today.get("wind_scale_day") or ""),
            visibility=visibility,
        ),
    ]
    location = forecast.get("location") or {}
    location_name = location.get("name") or city
    subtitle = f"{today.get('date') or _today_label(ip_info.get('timezone'))} · IP定位"
    body = "\n".join(
        [
            f"位置：{location_name}（{ip_info.get('region') or ip_info.get('country') or 'IP粗定位'}）",
            f"天气：{condition or '未知'}，{_format_num(today.get('temp_min'), '°C')}-{_format_num(today.get('temp_max'), '°C')}",
            f"降水：{_format_num(today.get('precip'), 'mm')}；湿度：{_format_num(today.get('humidity'), '%')}；UV：{_format_num(today.get('uv_index'))}",
            f"风：{today.get('wind_dir_day') or '未知'} {today.get('wind_scale_day') or '未知'}级",
            f"建议：{advice[0]}",
            f"注意：{' '.join(advice[1:])}",
            f"三日趋势：{_summarize_trend(daily)}",
        ]
    )
    return {
        "ok": True,
        "title": f"今日天气建议 - {location_name}",
        "subtitle": subtitle,
        "body": body,
        "source": "qweather",
        "ip_info": ip_info,
        "forecast": forecast,
    }


def _from_open_meteo(ip_info: Dict[str, Any], city: str, weather: Dict[str, Any], qweather_error: Dict[str, Any]) -> Dict[str, Any]:
    current = weather.get("current") or {}
    location = weather.get("location") or {}
    condition = str(current.get("condition") or "未知天气")
    temp = _to_float(current.get("temperature_c"))
    feels_like = _to_float(current.get("feels_like_c"))
    humidity = _to_float(current.get("humidity_percent"))
    precip = _to_float(current.get("precipitation_mm"))
    wind_speed = _to_float(current.get("wind_speed_kmh"))
    advice = [
        _clothing_advice(temp_min=feels_like or temp, temp_max=temp, condition=condition),
        *_risk_advice(
            condition=condition,
            precip=precip,
            humidity=humidity,
            uv_index=None,
            wind_speed=wind_speed,
            wind_scale="",
            visibility=None,
        ),
    ]
    location_name = location.get("name") or city
    body = "\n".join(
        [
            f"位置：{location_name}（{ip_info.get('region') or ip_info.get('country') or 'IP粗定位'}）",
            f"当前：{condition}，{_format_num(current.get('temperature_c'), '°C')}，体感 {_format_num(current.get('feels_like_c'), '°C')}",
            f"降水：{_format_num(current.get('precipitation_mm'), 'mm')}；湿度：{_format_num(current.get('humidity_percent'), '%')}",
            f"风速：{_format_num(current.get('wind_speed_kmh'), 'km/h')}，阵风 {_format_num(current.get('wind_gusts_kmh'), 'km/h')}",
            f"建议：{advice[0]}",
            f"注意：{' '.join(advice[1:])}",
            "备注：QWeather 日预报不可用，已回退到 Open-Meteo 当前天气。",
        ]
    )
    return {
        "ok": True,
        "title": f"当前天气建议 - {location_name}",
        "subtitle": f"{_today_label(ip_info.get('timezone'))} · IP定位",
        "body": body,
        "source": "open-meteo",
        "ip_info": ip_info,
        "weather": weather,
        "qweather_error": qweather_error,
    }


def build_daily_weather_advice(ip: Optional[str] = None, city: Optional[str] = None) -> Dict[str, Any]:
    """Build one Bark-ready daily weather notification payload."""
    ip_info = get_ip_info(ip)
    resolved_city = _resolve_city(ip_info, city)
    if not resolved_city:
        return {
            "ok": False,
            "title": "天气建议生成失败",
            "subtitle": _today_label(None),
            "body": f"无法根据 IP 获取城市信息：{ip_info.get('error', 'unknown error')}",
            "ip_info": ip_info,
        }

    forecast = get_qweather_forecast(resolved_city, days=3, lang="zh")
    if "error" not in forecast:
        return _from_qweather(ip_info=ip_info, city=resolved_city, forecast=forecast)

    weather = get_weather(resolved_city)
    if "error" not in weather:
        return _from_open_meteo(ip_info=ip_info, city=resolved_city, weather=weather, qweather_error=forecast)

    return {
        "ok": False,
        "title": "天气建议生成失败",
        "subtitle": resolved_city,
        "body": "\n".join(
            [
                f"IP 定位城市：{resolved_city}",
                f"QWeather 错误：{forecast.get('error')}",
                f"Open-Meteo 错误：{weather.get('error')}",
            ]
        ),
        "ip_info": ip_info,
        "qweather_error": forecast,
        "weather_error": weather,
    }

