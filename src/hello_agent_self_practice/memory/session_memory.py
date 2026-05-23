"""Short-term memory for a single running conversation."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List

from .serializers import compact_json


@dataclass
class MemoryEntry:
    role: str
    content: str
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class SessionMemory:
    """In-memory state that survives across turns in one CLI session."""

    def __init__(self, max_turns: int = 8, max_observations: int = 8) -> None:
        self.max_turns = max_turns
        self.max_observations = max_observations
        self.facts: Dict[str, Any] = {}
        self.turns: List[MemoryEntry] = []
        self.tool_observations: List[Dict[str, Any]] = []

    def add_user_message(self, content: str) -> None:
        self._append_turn("user", content)

    def add_assistant_message(self, content: str) -> None:
        self._append_turn("assistant", content)

    def remember_fact(self, key: str, value: Any) -> None:
        if value not in (None, ""):
            self.facts[key] = value

    def add_observation(self, tool_name: str, observation: Dict[str, Any]) -> None:
        self.tool_observations.append(
            {
                "tool": tool_name,
                "observation": observation,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )
        self.tool_observations = self.tool_observations[-self.max_observations :]
        self._learn_from_observation(tool_name, observation)

    def build_context(self) -> str:
        if not self.facts and not self.turns and not self.tool_observations:
            return "无"

        parts = []
        if self.facts:
            parts.append("已知用户/会话事实:\n" + compact_json(self.facts, 1000))

        if self.tool_observations:
            recent = self.tool_observations[-3:]
            parts.append("最近工具观察:\n" + compact_json(recent, 1800))

        if self.turns:
            lines = [f"- {entry.role}: {entry.content}" for entry in self.turns[-self.max_turns :]]
            parts.append("最近对话:\n" + "\n".join(lines))

        return "\n\n".join(parts)

    def dump(self) -> str:
        return compact_json(
            {
                "facts": self.facts,
                "recent_turns": [entry.__dict__ for entry in self.turns[-self.max_turns :]],
                "recent_tool_observations": self.tool_observations[-self.max_observations :],
            },
            3000,
        )

    def _append_turn(self, role: str, content: str) -> None:
        self.turns.append(MemoryEntry(role=role, content=content))
        self.turns = self.turns[-self.max_turns :]

    def _learn_from_observation(self, tool_name: str, observation: Dict[str, Any]) -> None:
        if tool_name == "get_weather":
            location = observation.get("location") or {}
            current = observation.get("current") or {}
            self.remember_fact("last_city", location.get("name"))
            self.remember_fact("last_country", location.get("country"))
            self.remember_fact("last_weather", current)
        elif tool_name == "get_qweather_forecast":
            location = observation.get("location") or {}
            self.remember_fact("last_city", location.get("name"))
            self.remember_fact("last_country", location.get("country"))
            self.remember_fact("last_qweather_forecast", observation.get("daily"))
        elif tool_name == "get_ip_info":
            self.remember_fact("last_ip", observation.get("ip"))
            self.remember_fact("last_ip_city", observation.get("city"))
            self.remember_fact("last_ip_country", observation.get("country"))
            self.remember_fact("last_timezone", observation.get("timezone"))
        elif tool_name == "plan_google_maps_route":
            self.remember_fact("last_route_origin", observation.get("origin"))
            self.remember_fact("last_route_destination", observation.get("destination"))
            self.remember_fact("last_route_mode", observation.get("travel_mode"))
            routes = observation.get("routes") or []
            if routes:
                self.remember_fact("last_route_summary", routes[0])
        elif tool_name == "tavily_search":
            self.remember_fact("last_search_query", observation.get("query"))
