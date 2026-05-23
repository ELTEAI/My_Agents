---
name: web-search
description: >
  Use this skill when the user asks for current web information, latest news,
  search results, local alerts, traffic updates, recent policy changes, events,
  or any fact that should be verified with Tavily search.
version: 1.0.0
priority: 20
allowed_tools:
  - tavily_search
triggers:
  - 搜索
  - 查找
  - 最新
  - 新闻
  - 预警
  - 交通
  - 活动
  - 网页
  - 网络
  - 实时
  - tavily
  - search
  - latest
  - news
---

# Web Search

Use this skill only for Tavily-backed web search and current information lookup.

## Workflow

1. Build a specific search query from the user's request.
2. Call `tavily_search({"query": "<query>", "max_results": 5})`.
3. Summarize in Chinese:
   - Direct answer when available
   - Key results with source URLs
   - Any uncertainty or stale-source caveat

## Rules

- Do not call weather or IP tools from this skill.
- Use search for time-sensitive claims instead of relying on model memory.
- Keep source references concise.

