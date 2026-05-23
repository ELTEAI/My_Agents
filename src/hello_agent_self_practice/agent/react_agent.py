"""ReAct agent implementation."""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional, Protocol

from ..mcp import LocalMCPClient
from ..memory import SessionMemory
from .advisor import summarize_weather_advice
from .prompts import FINALIZER_PROMPT_TEMPLATE, REACT_PROMPT_TEMPLATE
from .skill_loader import Skill, SkillLoader


class ChatClient(Protocol):
    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.0) -> str:
        ...


class ReActAgent:
    def __init__(
        self,
        llm_client: ChatClient,
        mcp_client: Optional[LocalMCPClient] = None,
        memory: Optional[SessionMemory] = None,
        skill_loader: Optional[SkillLoader] = None,
        max_steps: int = 6,
        debug: bool = False,
    ) -> None:
        self.llm_client = llm_client
        self.mcp_client = mcp_client or LocalMCPClient()
        self.memory = memory or SessionMemory()
        self.skill_loader = skill_loader or SkillLoader()
        self.max_steps = max_steps
        self.debug = debug

    def run(
        self,
        question: str,
        selected_skills: Optional[List[Skill]] = None,
        allowed_tools: Optional[List[str]] = None,
        record_user: bool = True,
    ) -> str:
        if record_user:
            self.memory.add_user_message(question)
        selected_skills = selected_skills if selected_skills is not None else self.skill_loader.select_skills(question, self.memory.facts)
        allowed_tools = allowed_tools if allowed_tools is not None else self.skill_loader.allowed_tools_for(selected_skills)
        history: List[str] = []

        for step in range(1, self.max_steps + 1):
            prompt = REACT_PROMPT_TEMPLATE.format(
                memory=self.memory.build_context(),
                skills=self.skill_loader.render_for_prompt(selected_skills),
                tools=self._tools_for_prompt(allowed_tools),
                question=question,
                history="\n".join(history) if history else "无",
            )
            response = self.llm_client.chat([{"role": "user", "content": prompt}], temperature=0)
            thought, action = self._parse_react_response(response)

            if self.debug:
                print(f"\n[step {step}] Thought: {thought}")
                print(f"[step {step}] Action: {action}")

            if not action:
                final = response.strip()
                self.memory.add_assistant_message(final)
                return final

            finish = self._parse_finish(action)
            if finish is not None:
                self.memory.add_assistant_message(finish)
                return finish

            tool_name, arguments = self._parse_tool_action(action)
            if not tool_name:
                history.append(f"Observation: 无法解析 Action：{action}")
                continue
            if allowed_tools and tool_name not in allowed_tools:
                history.append(f"Observation: 工具 {tool_name} 不在当前 Skill 允许范围内。")
                continue

            observation = self.mcp_client.call_tool(tool_name, arguments)
            self.memory.add_observation(tool_name, observation)
            history.append(f"Thought: {thought}")
            history.append(f"Action: {tool_name}({json.dumps(arguments, ensure_ascii=False)})")
            history.append(f"Observation: {json.dumps(observation, ensure_ascii=False)}")

            if self.debug:
                print(f"[step {step}] Observation: {json.dumps(observation, ensure_ascii=False)}")

        final = self._finalize(question, history)
        self.memory.add_assistant_message(final)
        return final

    def _tools_for_prompt(self, allowed_tools: Optional[List[str]] = None) -> str:
        lines = []
        for tool in self.mcp_client.list_tools():
            if allowed_tools and tool["name"] not in allowed_tools:
                continue
            schema = json.dumps(tool.get("inputSchema", {}), ensure_ascii=False)
            lines.append(f"- {tool['name']}: {tool.get('description', '')}; 参数 JSON Schema: {schema}")
        return "\n".join(lines) if lines else "无"

    def _finalize(self, question: str, history: List[str]) -> str:
        prompt = FINALIZER_PROMPT_TEMPLATE.format(
            question=question,
            memory=self.memory.build_context(),
            history="\n".join(history),
        )
        try:
            answer = self.llm_client.chat([{"role": "user", "content": prompt}], temperature=0)
            if answer.strip():
                return answer.strip()
        except Exception:
            pass

        last_weather = self.memory.facts.get("last_weather")
        if last_weather:
            observation = next(
                (
                    item["observation"]
                    for item in reversed(self.memory.tool_observations)
                    if item["tool"] == "get_weather"
                ),
                {},
            )
            return summarize_weather_advice(observation)
        return "我已经尝试获取信息，但还不足以给出可靠建议。请补充城市、IP 或具体场景。"

    @staticmethod
    def _parse_react_response(text: str) -> tuple[str, str]:
        thought_match = re.search(r"Thought:\s*(.*?)(?=\nAction:|$)", text, re.DOTALL | re.IGNORECASE)
        action_match = re.search(r"Action:\s*(.*?)\s*$", text, re.DOTALL | re.IGNORECASE)
        thought = thought_match.group(1).strip() if thought_match else ""
        action = action_match.group(1).strip() if action_match else ""
        return thought, action

    @staticmethod
    def _parse_finish(action: str) -> Optional[str]:
        match = re.match(r"Finish\((.*)\)\s*$", action, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1).strip()
        return None

    @staticmethod
    def _parse_tool_action(action: str) -> tuple[str, Dict[str, Any]]:
        match = re.match(r"([A-Za-z_][A-Za-z0-9_]*)\((.*)\)\s*$", action, re.DOTALL)
        if not match:
            return "", {}
        name = match.group(1)
        raw_args = match.group(2).strip()
        if not raw_args:
            return name, {}
        try:
            args = json.loads(raw_args)
        except json.JSONDecodeError:
            return "", {}
        if not isinstance(args, dict):
            return "", {}
        return name, args
