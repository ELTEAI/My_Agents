"""Deterministic advisory helpers used as a backup to the LLM."""

from __future__ import annotations

from typing import Any, Dict


def summarize_weather_advice(weather: Dict[str, Any]) -> str:
    current = weather.get("current") or {}
    location = weather.get("location") or {}
    temp = current.get("temperature_c")
    feels = current.get("feels_like_c")
    condition = current.get("condition", "未知")
    wind = current.get("wind_speed_kmh")
    rain = current.get("precipitation_mm")

    clothing = "建议按常规季节穿着。"
    if isinstance(feels, (int, float)):
        if feels <= 0:
            clothing = "建议穿厚羽绒服、保暖内搭、帽子和手套。"
        elif feels <= 8:
            clothing = "建议穿厚外套或薄羽绒服，搭配毛衣。"
        elif feels <= 16:
            clothing = "建议穿夹克、卫衣或风衣，早晚加一层。"
        elif feels <= 24:
            clothing = "建议穿长袖、薄外套或轻便上衣。"
        else:
            clothing = "建议穿短袖或轻薄透气衣物，并注意防晒。"

    cautions = []
    if isinstance(rain, (int, float)) and rain > 0:
        cautions.append("有降水，带伞并选择防滑鞋。")
    if isinstance(wind, (int, float)) and wind >= 30:
        cautions.append("风力偏大，避免穿过于宽松或易被吹起的外套。")
    if not cautions:
        cautions.append("暂无明显天气风险，仍建议出门前复查实时天气。")

    return (
        f"基础数据：{location.get('name', '目标城市')}，{condition}，"
        f"气温 {temp}°C，体感 {feels}°C，风速 {wind} km/h。\n"
        f"穿衣建议：{clothing}\n"
        f"注意事项：{' '.join(cautions)}"
    )

