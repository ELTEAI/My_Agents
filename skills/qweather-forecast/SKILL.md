---
name: qweather-forecast
description: >
  Use this skill when the user asks for multi-day weather forecasts, future weather,
  3/7/10/15/30-day forecasts, weekly weather trends, or explicitly asks to use
  QWeather/和风天气. This skill uses QWeather GeoAPI and daily forecast data.
version: 1.0.0
priority: 35
exclusive: true
allowed_tools:
  - get_qweather_forecast
triggers:
  - 天气预报
  - 未来天气
  - 明天天气
  - 后天天气
  - 未来3天
  - 未来三天
  - 未来7天
  - 未来七天
  - 未来10天
  - 未来15天
  - 未来30天
  - 这周天气
  - 一周天气
  - 多日预报
  - 日期范围天气
  - 和风天气
  - qweather
  - forecast
  - 3-day
  - 7-day
---

# QWeather Forecast

Use this skill for multi-day forecast questions powered by QWeather.

## Workflow

1. Determine the requested city.
   - Use a city named by the user.
   - Reuse `last_city` from session memory for follow-up forecast questions.
   - If the city is ambiguous, pass `adm` when the user supplied province/state/country-level context.

2. Determine forecast length.
   - Use `3` for short forecast questions.
   - Use `7` for weekly or "一周" questions.
   - Use `10`, `15`, or `30` only when explicitly requested.

3. Call `get_qweather_forecast`.
   - Example: `get_qweather_forecast({"city": "北京", "days": 7, "lang": "zh", "unit": "m"})`.

4. Answer in Chinese with:
   - QWeather location match
   - Forecast update time
   - Daily forecast table or concise bullet list
   - Trend summary: temperature range, rain/snow risk, wind, UV if relevant
   - Practical advice for clothing, umbrella, commute, or outdoor plans when relevant

## Rules

- Do not call the Open-Meteo `get_weather` tool from this skill.
- Do not invent forecast fields that QWeather did not return.
- Mention QWeather as the data source.
- If QWeather returns `qweather_configuration` or HTTP 403 errors, explain that QWeather requires both `qweather_api_key` and the dedicated `qweather_api_host` from Console Settings. Tell the user to add `qweather_api_host=...qweatherapi.com` to `.env`.
