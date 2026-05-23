from __future__ import annotations

import sys
import unittest
from pathlib import Path
from typing import Dict, List


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from hello_agent_self_practice.agent.general_agent import GeneralAgent
from hello_agent_self_practice.memory import SessionMemory


class FakeChatLLM:
    def __init__(self) -> None:
        self.messages = []

    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.0) -> str:
        self.messages.append(messages)
        return "这是普通大模型对话回答。"


class FakeReActLLM:
    def __init__(self) -> None:
        self.responses = [
            'Thought: 需要天气数据。\nAction: get_weather({"city": "Budapest"})',
            "Thought: 可以回答。\nAction: Finish(布达佩斯天气适合穿轻薄外套。)",
        ]

    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.0) -> str:
        return self.responses.pop(0)


class GuardMCP:
    def list_tools(self):
        raise AssertionError("general chat should not list tools")

    def call_tool(self, name, arguments):
        raise AssertionError("general chat should not call tools")


class WeatherMCP:
    def __init__(self) -> None:
        self.called = False

    def list_tools(self):
        return [
            {
                "name": "get_weather",
                "description": "weather",
                "inputSchema": {"type": "object", "properties": {"city": {"type": "string"}}},
            },
            {
                "name": "get_ip_info",
                "description": "ip",
                "inputSchema": {"type": "object", "properties": {"ip": {"type": "string"}}},
            },
            {
                "name": "get_qweather_forecast",
                "description": "qweather",
                "inputSchema": {"type": "object", "properties": {"city": {"type": "string"}}},
            },
            {
                "name": "tavily_search",
                "description": "search",
                "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}}},
            },
        ]

    def call_tool(self, name, arguments):
        self.called = True
        return {
            "location": {"name": arguments["city"], "country": "Hungary"},
            "current": {"temperature_c": 20, "condition": "晴朗"},
        }


class GeneralAgentTest(unittest.TestCase):
    def test_unrelated_question_uses_normal_chat_without_tools(self) -> None:
        llm = FakeChatLLM()
        agent = GeneralAgent(llm_client=llm, mcp_client=GuardMCP(), memory=SessionMemory())

        answer = agent.run("帮我解释一下 Python 装饰器")

        self.assertEqual("这是普通大模型对话回答。", answer)
        self.assertIn("通用中文 AI 助手", llm.messages[0][0]["content"])

        result = agent.run_with_trace("再解释一下闭包")
        self.assertEqual("chat", result.mode)
        self.assertEqual([], result.skills)

    def test_skill_question_routes_to_react_and_tools(self) -> None:
        mcp = WeatherMCP()
        agent = GeneralAgent(llm_client=FakeReActLLM(), mcp_client=mcp, memory=SessionMemory())

        answer = agent.run("我在布达佩斯出门穿什么？")

        self.assertTrue(mcp.called)
        self.assertIn("[Skill] weather-advisor", answer)
        self.assertIn("[Tools] get_weather", answer)
        self.assertIn("轻薄外套", answer)
        self.assertEqual("Budapest", agent.memory.facts["last_city"])

    def test_can_hide_skill_trace(self) -> None:
        mcp = WeatherMCP()
        agent = GeneralAgent(llm_client=FakeReActLLM(), mcp_client=mcp, memory=SessionMemory())

        answer = agent.run("我在布达佩斯出门穿什么？", show_skill_trace=False)

        self.assertNotIn("[Skill]", answer)
        self.assertIn("轻薄外套", answer)

    def test_local_weather_question_routes_to_outdoor_context_with_ip_tool(self) -> None:
        class InspectingLLM:
            def __init__(self) -> None:
                self.first_prompt = ""
                self.responses = [
                    "Thought: 需要先根据当前公网 IP 推断位置。\nAction: Finish(需要调用 IP 定位。)",
                ]

            def chat(self, messages: List[Dict[str, str]], temperature: float = 0.0) -> str:
                self.first_prompt = messages[0]["content"]
                return self.responses.pop(0)

        llm = InspectingLLM()
        agent = GeneralAgent(llm_client=llm, mcp_client=WeatherMCP(), memory=SessionMemory())

        answer = agent.run("明天我这的天气怎么样？")

        self.assertIn("## outdoor-context-advisor", llm.first_prompt)
        self.assertIn("get_ip_info", llm.first_prompt)
        self.assertIn("get_qweather_forecast", llm.first_prompt)
        self.assertIn("[Skill] outdoor-context-advisor", answer)


if __name__ == "__main__":
    unittest.main()
