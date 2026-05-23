"""Tavily search API tool."""

from __future__ import annotations

import json
import os
import urllib.request
from datetime import datetime, timezone
from typing import Any, Dict

from ..config import load_env_file


def _post_json(url: str, payload: Dict[str, Any], timeout: int = 20) -> Dict[str, Any]:
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "hello-agent-self-practice/0.1",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def tavily_search(query: str, max_results: int = 5) -> Dict[str, Any]:
    """Search the web using Tavily."""
    load_env_file()
    api_key = os.getenv("TAVILY_API_KEY", "").strip()
    query = query.strip()
    if not query:
        return {"error": "query is required"}
    if not api_key:
        return {"error": "TAVILY_API_KEY is not configured"}

    payload = {
        "api_key": api_key,
        "query": query,
        "search_depth": "basic",
        "include_answer": True,
        "include_raw_content": False,
        "max_results": max(1, min(int(max_results), 10)),
    }
    data = _post_json("https://api.tavily.com/search", payload)

    return {
        "source": "tavily",
        "query": query,
        "answer": data.get("answer"),
        "results": [
            {
                "title": item.get("title"),
                "url": item.get("url"),
                "content": item.get("content"),
                "score": item.get("score"),
            }
            for item in data.get("results", [])
        ],
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }

