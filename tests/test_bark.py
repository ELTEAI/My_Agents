from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
for path in (ROOT, SRC):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from bark.bark_client import BarkConfig, load_bark_config, push_bark
from bark.daily_weather_advice import build_daily_weather_advice


class BarkTest(unittest.TestCase):
    def test_load_bark_config_parses_push_url_with_extra_path(self) -> None:
        with patch.dict(
            os.environ,
            {
                "bark_push_url": "https://api.day.app/device-key-123/这里改成你自己的推送内容",
                "bark_device_key": "",
                "bark_server_url": "",
            },
            clear=True,
        ):
            with patch("bark.bark_client.load_env_file", return_value=None):
                config = load_bark_config()

        self.assertEqual("https://api.day.app", config.server_url)
        self.assertEqual("device-key-123", config.device_key)

    def test_push_bark_builds_json_payload(self) -> None:
        config = BarkConfig(server_url="https://api.day.app", device_key="device-key-123")
        with patch("bark.bark_client._post_json", return_value={"code": 200, "message": "success"}) as post_json:
            result = push_bark("标题", "内容", subtitle="副标题", config=config)

        self.assertEqual(200, result["code"])
        endpoint, payload = post_json.call_args.args[:2]
        self.assertEqual("https://api.day.app/device-key-123", endpoint)
        self.assertEqual("标题", payload["title"])
        self.assertEqual("内容", payload["body"])
        self.assertEqual("副标题", payload["subtitle"])
        self.assertEqual("daily-weather", payload["group"])

    def test_daily_weather_advice_uses_ip_city_and_qweather(self) -> None:
        ip_info = {
            "ip": "1.2.3.4",
            "country": "匈牙利",
            "region": "Budapest",
            "city": "Budapest",
            "timezone": "Europe/Budapest",
        }
        forecast = {
            "source": "qweather",
            "location": {"name": "Budapest"},
            "daily": [
                {
                    "date": "2026-05-23",
                    "temp_max": "24",
                    "temp_min": "14",
                    "text_day": "小雨",
                    "text_night": "多云",
                    "wind_dir_day": "西北风",
                    "wind_scale_day": "3",
                    "wind_speed_day": "12",
                    "humidity": "70",
                    "precip": "1.2",
                    "visibility": "20",
                    "uv_index": "4",
                }
            ],
        }

        with patch("bark.daily_weather_advice.get_ip_info", return_value=ip_info):
            with patch("bark.daily_weather_advice.get_qweather_forecast", return_value=forecast):
                result = build_daily_weather_advice()

        self.assertTrue(result["ok"])
        self.assertIn("Budapest", result["title"])
        self.assertIn("小雨", result["body"])
        self.assertIn("带伞", result["body"])

    def test_daily_weather_advice_falls_back_to_open_meteo(self) -> None:
        ip_info = {"city": "Budapest", "region": "Budapest", "country": "匈牙利"}
        weather = {
            "source": "open-meteo",
            "location": {"name": "Budapest"},
            "current": {
                "condition": "晴朗",
                "temperature_c": 22,
                "feels_like_c": 21,
                "humidity_percent": 50,
                "precipitation_mm": 0,
                "wind_speed_kmh": 10,
                "wind_gusts_kmh": 18,
            },
        }

        with patch("bark.daily_weather_advice.get_ip_info", return_value=ip_info):
            with patch("bark.daily_weather_advice.get_qweather_forecast", return_value={"error": "qweather failed"}):
                with patch("bark.daily_weather_advice.get_weather", return_value=weather):
                    result = build_daily_weather_advice()

        self.assertTrue(result["ok"])
        self.assertEqual("open-meteo", result["source"])
        self.assertIn("Open-Meteo", result["body"])


if __name__ == "__main__":
    unittest.main()
