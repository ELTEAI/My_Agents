from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from hello_agent_self_practice.mcp import StdioMCPClient


class StdioMCPClientTest(unittest.TestCase):
    def test_lists_tools_without_installing_package(self) -> None:
        with StdioMCPClient() as client:
            names = [tool["name"] for tool in client.list_tools()]

        self.assertEqual(
            ["get_weather", "get_qweather_forecast", "get_ip_info", "plan_google_maps_route", "tavily_search"],
            names,
        )


if __name__ == "__main__":
    unittest.main()
