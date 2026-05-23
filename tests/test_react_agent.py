from __future__ import annotations

import sys
import unittest
from pathlib import Path
from typing import Dict, List


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from hello_agent_self_practice.agent.react_agent import ReActAgent
from hello_agent_self_practice.memory import SessionMemory


class FakeLLM:
    def __init__(self) -> None:
        self.responses = [
            'Thought: 需要查询天气。\nAction: get_weather({"city": "Budapest"})',
            "Thought: 已经有天气数据。\nAction: Finish(基础数据：Budapest 晴朗。穿衣建议：穿轻薄外套。)",
        ]

    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.0) -> str:
        return self.responses.pop(0)


class FakeMCP:
    def list_tools(self):
        return [
            {
                "name": "get_weather",
                "description": "weather",
                "inputSchema": {"type": "object", "properties": {"city": {"type": "string"}}},
            }
        ]

    def call_tool(self, name, arguments):
        return {
            "location": {"name": arguments["city"], "country": "Hungary"},
            "current": {"temperature_c": 20, "condition": "晴朗"},
        }


class ReActAgentTest(unittest.TestCase):
    def test_react_agent_calls_tool_and_updates_memory(self) -> None:
        memory = SessionMemory()
        agent = ReActAgent(llm_client=FakeLLM(), mcp_client=FakeMCP(), memory=memory, max_steps=3)

        answer = agent.run("我在布达佩斯出门穿什么？")

        self.assertIn("穿衣建议", answer)
        self.assertEqual("Budapest", memory.facts["last_city"])


if __name__ == "__main__":
    unittest.main()

