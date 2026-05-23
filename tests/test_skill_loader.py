from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from hello_agent_self_practice.agent.skill_loader import SkillLoader


class SkillLoaderTest(unittest.TestCase):
    def test_loads_decoupled_skills(self) -> None:
        loader = SkillLoader(ROOT / "skills")
        names = [skill.name for skill in loader.skills]

        self.assertEqual(
            [
                "google-maps-route-planner",
                "ip-location",
                "outdoor-context-advisor",
                "qweather-forecast",
                "weather-advisor",
                "web-search",
            ],
            sorted(names),
        )
        rendered = loader.render_for_prompt(loader.skills)
        self.assertIn("get_weather", rendered)
        self.assertIn("get_qweather_forecast", rendered)
        self.assertIn("plan_google_maps_route", rendered)
        self.assertIn("tavily_search", rendered)

        skill_by_name = {skill.name: skill for skill in loader.skills}
        self.assertEqual(["get_weather"], skill_by_name["weather-advisor"].allowed_tools)
        self.assertEqual(["get_qweather_forecast"], skill_by_name["qweather-forecast"].allowed_tools)
        self.assertEqual(["plan_google_maps_route"], skill_by_name["google-maps-route-planner"].allowed_tools)
        self.assertTrue(skill_by_name["qweather-forecast"].exclusive)
        self.assertTrue(skill_by_name["google-maps-route-planner"].exclusive)
        self.assertEqual(["get_ip_info"], skill_by_name["ip-location"].allowed_tools)
        self.assertEqual(["tavily_search"], skill_by_name["web-search"].allowed_tools)
        self.assertEqual(
            ["get_ip_info", "get_weather", "get_qweather_forecast", "tavily_search"],
            skill_by_name["outdoor-context-advisor"].allowed_tools,
        )

    def test_selects_skill_for_weather_question(self) -> None:
        loader = SkillLoader(ROOT / "skills")
        selected = loader.select_skills("布达佩斯今天出门穿什么？")

        self.assertEqual(["weather-advisor"], [skill.name for skill in selected])

    def test_selects_qweather_forecast_for_multi_day_forecast(self) -> None:
        loader = SkillLoader(ROOT / "skills")
        selected = loader.select_skills("北京未来7天天气预报")

        self.assertEqual(["qweather-forecast"], [skill.name for skill in selected])

    def test_selects_qweather_forecast_for_date_range_weather(self) -> None:
        loader = SkillLoader(ROOT / "skills")
        selected = loader.select_skills("27号--30号伊斯坦布尔天气怎么样？")

        self.assertEqual(["qweather-forecast"], [skill.name for skill in selected])

    def test_selects_qweather_forecast_for_month_date_range_weather(self) -> None:
        loader = SkillLoader(ROOT / "skills")
        selected = loader.select_skills("5月27日至30日伊斯坦布尔天气怎么样？")

        self.assertEqual(["qweather-forecast"], [skill.name for skill in selected])

    def test_selects_ip_skill_for_ip_question(self) -> None:
        loader = SkillLoader(ROOT / "skills")
        selected = loader.select_skills("帮我查一下 8.8.8.8 这个 IP 地址")

        self.assertEqual(["ip-location"], [skill.name for skill in selected])

    def test_selects_google_maps_route_skill_for_route_question(self) -> None:
        loader = SkillLoader(ROOT / "skills")
        selected = loader.select_skills("从布达佩斯机场到市中心怎么走？")

        self.assertEqual(["google-maps-route-planner"], [skill.name for skill in selected])
        self.assertEqual(["plan_google_maps_route"], loader.allowed_tools_for(selected))

    def test_selects_google_maps_route_for_user_route_wording(self) -> None:
        loader = SkillLoader(ROOT / "skills")
        selected = loader.select_skills("规划一下 伊斯坦布尔机场到圣索菲亚大教堂路线")

        self.assertEqual(["google-maps-route-planner"], [skill.name for skill in selected])

    def test_selects_google_maps_route_for_transit_followup_wording(self) -> None:
        loader = SkillLoader(ROOT / "skills")
        selected = loader.select_skills("给出坐公交的路线规划")

        self.assertEqual(["google-maps-route-planner"], [skill.name for skill in selected])

    def test_lists_loaded_skill_names(self) -> None:
        loader = SkillLoader(ROOT / "skills")

        self.assertIn("google-maps-route-planner", loader.list_skill_names())

    def test_selects_web_search_for_latest_question(self) -> None:
        loader = SkillLoader(ROOT / "skills")
        selected = loader.select_skills("搜索一下布达佩斯最新交通新闻")

        self.assertEqual(["web-search"], [skill.name for skill in selected])

    def test_selects_outdoor_context_for_location_inference_question(self) -> None:
        loader = SkillLoader(ROOT / "skills")
        selected = loader.select_skills("我现在出门适合骑车吗？")

        self.assertEqual(["outdoor-context-advisor"], [skill.name for skill in selected])

    def test_selects_outdoor_context_for_my_local_tomorrow_weather(self) -> None:
        loader = SkillLoader(ROOT / "skills")
        selected = loader.select_skills("明天我这的天气怎么样？")

        self.assertEqual(["outdoor-context-advisor"], [skill.name for skill in selected])
        self.assertEqual(
            ["get_ip_info", "get_weather", "get_qweather_forecast", "tavily_search"],
            loader.allowed_tools_for(selected),
        )

    def test_selects_contextual_weather_followup_only(self) -> None:
        loader = SkillLoader(ROOT / "skills")
        selected = loader.select_skills("那晚上呢？", {"last_city": "Budapest"})

        self.assertEqual(["weather-advisor"], [skill.name for skill in selected])

    def test_does_not_select_skill_for_unrelated_question(self) -> None:
        loader = SkillLoader(ROOT / "skills")
        selected = loader.select_skills("帮我解释一下 Python 装饰器")

        self.assertEqual([], selected)


if __name__ == "__main__":
    unittest.main()
