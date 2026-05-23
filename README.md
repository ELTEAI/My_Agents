# Hello Agent Self Practice

This project is a self-contained Agent application inspired by the `hello-agents` tutorial. It keeps all code, tools, MCP logic, skills, and tests inside this directory.

## What It Includes

- A local MCP-style tool server and client.
- Self-defined tools for weather, IP lookup, and Tavily web search.
- Claude Code-style Skill folders with `SKILL.md`, `agents/`, and optional `references/`.
- A ReAct agent loop.
- A general chat agent that routes into ReAct only when a Skill matches the user request.
- Session memory that persists within one CLI session.

## Skills

The MCP layer remains a single tool service, but Skills are decoupled by responsibility:

- `weather-advisor`: weather and clothing advice through `get_weather`.
- `qweather-forecast`: multi-day QWeather forecast through `get_qweather_forecast`.
- `ip-location`: IP lookup and approximate location through `get_ip_info`.
- `google-maps-route-planner`: route planning through `plan_google_maps_route`.
- `web-search`: current web lookup through `tavily_search`.
- `outdoor-context-advisor`: orchestration for outdoor questions that need location, weather, and optional search.

## Environment

Use the existing `.env` in this directory. The app reads:

```env
API_KEY=
BASE_URL=
MODEL_ID=
LLM_TIMEOUT=60
TAVILY_API_KEY=
qweather_api_key=
qweather_api_host=
google_maps_api_key=
```

QWeather requires both an API key and your dedicated API Host from QWeather Console Settings. Do not use legacy shared hosts such as `devapi.qweather.com`.
The app reads QWeather variable names case-insensitively, but lowercase `qweather_api_host` is recommended.
Google Maps routing requires `google_maps_api_key` and an enabled Google Maps Routes API in the same Google Cloud project.

## Run

From this directory:

```bash
python run.py "我在布达佩斯，今天出门穿什么？"
```

For an interactive session with memory:

```bash
python run.py
```

Inside interactive mode, use:

```text
:memory
:skills
:diagnose-google-maps
:quit
```

Normal conversation does not expose MCP tools to the model. Tool calling happens only after a Skill in `skills/` matches the user request.

When a Skill is used, the CLI displays a short trace before the model answer:

```text
[Skill] weather-advisor
[Tools] get_weather
```

## Test

```bash
python -m unittest discover -s tests
```
