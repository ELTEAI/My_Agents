"""General-purpose agent with skill routing."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Protocol

from ..mcp import LocalMCPClient
from ..memory import SessionMemory
from .prompts import GENERAL_CHAT_PROMPT_TEMPLATE
from .react_agent import ReActAgent
from .skill_loader import SkillLoader


class ChatClient(Protocol):
    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.0) -> str:
        ...


@dataclass(frozen=True)
class AgentResult:
    answer: str
    mode: str
    skills: List[str] = field(default_factory=list)
    tools: List[str] = field(default_factory=list)

    def display(self, show_skill_trace: bool = True) -> str:
        if show_skill_trace and self.skills:
            skills = ", ".join(self.skills)
            tools = ", ".join(self.tools) if self.tools else "无"
            return f"[Skill] {skills}\n[Tools] {tools}\n\n{self.answer}"
        return self.answer


class GeneralAgent:
    """Chat normally unless a local Skill should handle the request."""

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
        self.debug = debug
        self.react_agent = ReActAgent(
            llm_client=self.llm_client,
            mcp_client=self.mcp_client,
            memory=self.memory,
            skill_loader=self.skill_loader,
            max_steps=max_steps,
            debug=debug,
        )

    def run(self, user_input: str, show_skill_trace: bool = True) -> str:
        return self.run_with_trace(user_input).display(show_skill_trace=show_skill_trace)

    def run_with_trace(self, user_input: str) -> AgentResult:
        self.memory.add_user_message(user_input)
        selected_skills = self.skill_loader.select_skills(user_input, self.memory.facts)

        if selected_skills:
            allowed_tools = self.skill_loader.allowed_tools_for(selected_skills)
            if self.debug:
                names = ", ".join(skill.name for skill in selected_skills)
                print(f"[router] skill mode: {names}")
            answer = self.react_agent.run(
                user_input,
                selected_skills=selected_skills,
                allowed_tools=allowed_tools,
                record_user=False,
            )
            return AgentResult(
                answer=answer,
                mode="skill",
                skills=[skill.name for skill in selected_skills],
                tools=allowed_tools,
            )

        if self.debug:
            print("[router] general chat mode")

        messages = [
            {
                "role": "system",
                "content": GENERAL_CHAT_PROMPT_TEMPLATE.format(memory=self.memory.build_context()),
            },
            {"role": "user", "content": user_input},
        ]
        answer = self.llm_client.chat(messages, temperature=0.2).strip()
        self.memory.add_assistant_message(answer)
        return AgentResult(answer=answer, mode="chat")
