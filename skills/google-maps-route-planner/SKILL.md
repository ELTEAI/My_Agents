---
name: google-maps-route-planner
description: >
  Use this skill when the user asks to plan a route, get directions, navigate
  between two places, compare driving/walking/bicycling/transit travel, avoid
  tolls or highways, or use Google Maps routing.
version: 1.0.0
priority: 35
exclusive: true
allowed_tools:
  - plan_google_maps_route
triggers:
  - 路线
  - 路线规划
  - 导航
  - 怎么走
  - 如何去
  - 到达
  - 开车
  - 驾车
  - 步行
  - 骑车
  - 自行车
  - 公交
  - 公共交通
  - 地铁
  - 避开收费
  - 避开高速
  - google maps
  - google map
  - route
  - directions
  - navigation
---

# Google Maps Route Planner

Use this skill to plan routes with Google Maps Routes API.

## Workflow

1. Determine origin and destination.
   - If either is missing, ask a concise follow-up question.
   - If the user supplied coordinates, pass them as `lat,lng`.
   - If the user supplied a Google place ID, pass it as `place_id:<id>`.

2. Determine travel mode.
   - Default to `DRIVE` if unspecified.
   - Use `WALK`, `BICYCLE`, `TRANSIT`, or `TWO_WHEELER` when the user asks for walking, cycling, public transit, or motorcycle routes.

3. Determine route options.
   - Pass `avoid_tolls`, `avoid_highways`, or `avoid_ferries` when requested.
   - Pass `intermediates` for explicit waypoints.
   - Pass `region_code` when a city name is ambiguous and the user supplied country context.

4. Call `plan_google_maps_route`.

5. Answer in Chinese with:
   - 起点、终点、交通方式
   - 推荐路线距离和预计时间
   - 关键分段或转向步骤 when available
   - 警告、限制、可能的歧义

## Rules

- Do not invent route distances or durations.
- Mention Google Maps as the route source.
- If the tool returns HTTP 403, explain that API restrictions may already include Routes API, but application restrictions, billing, wrong project, or a different key can still block local Python REST calls.
- Do not expose the API key.
