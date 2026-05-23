"""Claude-style skill loader."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List

from ..config import PROJECT_ROOT


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    body: str
    path: Path
    metadata: Dict[str, Any]

    @property
    def allowed_tools(self) -> List[str]:
        value = self.metadata.get("allowed_tools", [])
        return value if isinstance(value, list) else []

    @property
    def triggers(self) -> List[str]:
        value = self.metadata.get("triggers", [])
        return [item.lower() for item in value] if isinstance(value, list) else []

    @property
    def priority(self) -> int:
        value = self.metadata.get("priority", 0)
        try:
            return int(value)
        except (TypeError, ValueError):
            return 0

    @property
    def exclusive(self) -> bool:
        value = self.metadata.get("exclusive", False)
        return str(value).strip().lower() in {"true", "yes", "1"}


class SkillLoader:
    def __init__(self, skills_dir: Path | None = None, auto_reload: bool = True) -> None:
        self.skills_dir = skills_dir or PROJECT_ROOT / "skills"
        self.auto_reload = auto_reload
        self.skills = self.load_skills()

    def load_skills(self) -> List[Skill]:
        if not self.skills_dir.exists():
            return []

        skills = []
        for skill_file in sorted(self.skills_dir.glob("*/SKILL.md")):
            text = skill_file.read_text(encoding="utf-8")
            metadata, body = self._parse_frontmatter(text)
            name = metadata.get("name", skill_file.parent.name)
            description = metadata.get("description", "")
            skills.append(Skill(name=name, description=description, body=body.strip(), path=skill_file.parent, metadata=metadata))
        return skills

    def select_skills(self, user_input: str, facts: Dict[str, Any] | None = None) -> List[Skill]:
        if self.auto_reload:
            self.skills = self.load_skills()

        query = user_input.lower()
        selected = []
        for skill in self.skills:
            if self._should_select_qweather_forecast(skill, query):
                selected.append(skill)
                continue

            if self._should_select_google_maps_route(skill, query):
                selected.append(skill)
                continue

            triggers = skill.triggers or self._fallback_trigger_tokens(skill)
            if any(token in query for token in triggers):
                selected.append(skill)
                continue

            if self._is_contextual_followup(query, facts or {}) and self._supports_contextual_followup(skill):
                selected.append(skill)
        selected = sorted(selected, key=lambda skill: skill.priority, reverse=True)
        composite_skills = [skill for skill in selected if len(skill.allowed_tools) > 1]
        if composite_skills:
            return composite_skills
        if selected and selected[0].exclusive:
            return [selected[0]]
        return selected

    def allowed_tools_for(self, skills: Iterable[Skill]) -> List[str]:
        allowed = []
        for skill in skills:
            for tool_name in skill.allowed_tools:
                if tool_name not in allowed:
                    allowed.append(tool_name)
        return allowed

    def render_for_prompt(self, skills: List[Skill]) -> str:
        if not skills:
            return "无"
        rendered = []
        for skill in skills:
            rendered.append(f"## {skill.name}\n{skill.body}")
        return "\n\n".join(rendered)

    def list_skill_names(self) -> List[str]:
        if self.auto_reload:
            self.skills = self.load_skills()
        return [skill.name for skill in self.skills]

    @staticmethod
    def _parse_frontmatter(text: str) -> tuple[Dict[str, Any], str]:
        if not text.startswith("---"):
            return {}, text

        parts = text.split("---", 2)
        if len(parts) < 3:
            return {}, text

        raw_meta = parts[1]
        body = parts[2]
        metadata: Dict[str, Any] = {}
        current_key = ""
        current_block = False

        for raw_line in raw_meta.splitlines():
            line = raw_line.rstrip()
            if not line.strip() or line.strip().startswith("#"):
                continue
            if ":" in line and not line.startswith(" "):
                key, value = line.split(":", 1)
                current_key = key.strip()
                value = value.strip()
                current_block = value in {">", ">-", "|", "|-"}
                if current_block:
                    metadata[current_key] = ""
                elif not value:
                    metadata[current_key] = []
                else:
                    metadata[current_key] = value.strip('"').strip("'")
            elif current_key and line.strip().startswith("- "):
                item = line.strip()[2:].strip().strip('"').strip("'")
                if not isinstance(metadata.get(current_key), list):
                    metadata[current_key] = []
                metadata[current_key].append(item)
            elif current_key:
                if isinstance(metadata.get(current_key), list):
                    continue
                separator = " " if current_block else ""
                metadata[current_key] = (str(metadata.get(current_key, "")) + separator + line.strip()).strip()

        return metadata, body

    @staticmethod
    def _fallback_trigger_tokens(skill: Skill) -> List[str]:
        text = f"{skill.name} {skill.description}".lower()
        tokens = ["weather", "ip", "search", "天气", "穿衣", "出行", "预警"]
        return [token for token in tokens if token in text]

    @staticmethod
    def _should_select_qweather_forecast(skill: Skill, query: str) -> bool:
        if skill.name != "qweather-forecast":
            return False

        weather_intent = any(token in query for token in ["天气", "气温", "预报", "weather", "forecast"])
        if not weather_intent:
            return False

        date_range_patterns = [
            r"\d{1,2}\s*(?:号|日)?\s*(?:-|--|—|～|~|至|到)\s*\d{1,2}\s*(?:号|日)?",
            r"\d{1,2}\s*月\s*\d{1,2}\s*(?:号|日)?\s*(?:-|--|—|～|~|至|到)\s*\d{1,2}\s*(?:号|日)?",
            r"(?:未来|接下来|之后)\s*\d+\s*(?:天|日)",
            r"(?:一周|这周|下周|本周)",
            r"(?:明天|后天|大后天)",
        ]
        return any(re.search(pattern, query) for pattern in date_range_patterns)

    @staticmethod
    def _should_select_google_maps_route(skill: Skill, query: str) -> bool:
        if skill.name != "google-maps-route-planner":
            return False

        route_tokens = [
            "路线",
            "导航",
            "怎么走",
            "如何去",
            "坐公交",
            "公交",
            "地铁",
            "开车",
            "驾车",
            "打车",
            "步行",
            "骑车",
            "route",
            "directions",
            "navigation",
        ]
        if any(token in query for token in route_tokens):
            return True

        return bool(re.search(r"(?:从|由).{2,80}(?:到|去|前往).{2,80}", query))

    @staticmethod
    def _is_contextual_followup(query: str, facts: Dict[str, Any]) -> bool:
        if not facts.get("last_city") and not facts.get("last_weather"):
            return False
        followup_tokens = ["那", "晚上", "明天", "早上", "下午", "还", "继续", "出门", "穿什么"]
        return any(token in query for token in followup_tokens)

    @staticmethod
    def _supports_contextual_followup(skill: Skill) -> bool:
        return skill.allowed_tools == ["get_weather"]
