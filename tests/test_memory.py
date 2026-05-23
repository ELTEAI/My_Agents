from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from hello_agent_self_practice.memory import SessionMemory


class SessionMemoryTest(unittest.TestCase):
    def test_learns_city_from_weather_observation(self) -> None:
        memory = SessionMemory()
        memory.add_observation(
            "get_weather",
            {
                "location": {"name": "Budapest", "country": "Hungary"},
                "current": {"temperature_c": 20, "condition": "晴朗"},
            },
        )

        self.assertEqual("Budapest", memory.facts["last_city"])
        self.assertEqual("Hungary", memory.facts["last_country"])
        self.assertIn("Budapest", memory.build_context())

    def test_learns_last_route_from_google_maps_observation(self) -> None:
        memory = SessionMemory()
        memory.add_observation(
            "plan_google_maps_route",
            {
                "origin": "A",
                "destination": "B",
                "travel_mode": "DRIVE",
                "routes": [{"distance_meters": 1000, "duration_seconds": 600}],
            },
        )

        self.assertEqual("A", memory.facts["last_route_origin"])
        self.assertEqual("B", memory.facts["last_route_destination"])
        self.assertEqual("DRIVE", memory.facts["last_route_mode"])


if __name__ == "__main__":
    unittest.main()
