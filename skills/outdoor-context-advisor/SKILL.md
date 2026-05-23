---
name: outdoor-context-advisor
description: >
  Use this orchestration skill when the user needs outdoor advice but did not
  provide a city, asks for advice based on current IP/location, or asks to combine
  location, weather, and current local warnings/search context.
version: 1.0.0
priority: 50
allowed_tools:
  - get_ip_info
  - get_weather
  - get_qweather_forecast
  - tavily_search
triggers:
  - 我今天出门
  - 我现在出门
  - 我这
  - 我这里
  - 我这儿
  - 我这的
  - 我这边
  - 我所在
  - 我当前位置
  - 我的位置
  - 我当地
  - 当前城市天气
  - 根据我当前
  - 当前ip天气
  - 当前位置天气
  - 当地天气
  - 附近天气
  - 附近预警
  - 当地预警
  - 天气预警
  - 适合出门
  - 适合骑车
  - 适合跑步
---

# Outdoor Context Advisor

Use this skill to orchestrate location, weather, and optional web search.

## Workflow

1. Resolve location.
   - If the user gave a city, use it.
   - If no city is provided, call `get_ip_info({})` and use the returned city if available.
   - State that IP-derived location is approximate.

2. Fetch weather.
   - For current weather, call `get_weather({"city": "<city>"})`.
   - For tomorrow, future, weekly, or multi-day forecast questions, call `get_qweather_forecast({"city": "<city>", "days": 3})` or a longer supported range when requested.

3. Search only when needed.
   - Use `tavily_search` for alerts, disruptions, traffic, event conditions, or questions containing "预警", "最新", "交通", "活动", "是否适合".

4. Answer in Chinese:
   - 基础位置/天气数据
   - 穿衣或装备建议
   - 出行/运动/安全注意事项
   - 本地实时提醒 if search was used

## Rules

- Prefer this skill only for multi-context outdoor decisions.
- Do not use it for a simple named-city weather question; `weather-advisor` is better.
- Do not invent missing current alerts.
