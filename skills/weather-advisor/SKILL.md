---
name: weather-advisor
description: >
  Use this skill when the user asks about weather, temperature, rain, snow, wind,
  umbrellas, clothing, or outdoor comfort for a named or remembered city. It only
  uses weather data and does not infer IP location or search the web.
version: 1.0.0
priority: 20
allowed_tools:
  - get_weather
triggers:
  - 天气
  - 气温
  - 温度
  - 下雨
  - 下雪
  - 降雨
  - 风速
  - 湿度
  - 带伞
  - 穿衣
  - 穿什么
  - 出门
  - weather
  - temperature
  - rain
  - snow
  - umbrella
---

# Weather Advisor

Use this skill for weather-only advice when the location is supplied by the user or already present in session memory.

## Workflow

1. Determine the city.
   - Use the city named by the user.
   - For follow-up questions, reuse `last_city` from session memory when available.
   - If no city is known, ask for a city unless another selected Skill can infer location.

2. Call `get_weather({"city": "<city>"})`.

3. Answer in Chinese with:
   - 基础天气数据
   - 穿衣或带伞建议 when relevant
   - 天气注意事项

## Rules

- Do not call IP or web search tools from this skill.
- Do not invent weather values.
- For detailed thresholds, read `references/advice-rules.md` when needed.

