from __future__ import annotations

import os
import sys
import unittest
import urllib.error
from io import BytesIO
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from hello_agent_self_practice.tools.google_maps_routes import diagnose_google_maps_routes_api, plan_google_maps_route
from hello_agent_self_practice.tools.ip_lookup import get_ip_info
from hello_agent_self_practice.tools.qweather_forecast import get_qweather_forecast
from hello_agent_self_practice.tools.tavily_search import tavily_search
from hello_agent_self_practice.tools.weather import get_weather


class ToolTest(unittest.TestCase):
    def test_weather_tool_parses_open_meteo_data(self) -> None:
        geocode_response = {
            "results": [
                {
                    "name": "Budapest",
                    "country": "Hungary",
                    "admin1": "Budapest",
                    "latitude": 47.5,
                    "longitude": 19.04,
                    "timezone": "Europe/Budapest",
                }
            ]
        }
        weather_response = {
            "current": {
                "time": "2026-05-20T12:00",
                "temperature_2m": 21.0,
                "apparent_temperature": 20.5,
                "relative_humidity_2m": 55,
                "precipitation": 0,
                "rain": 0,
                "snowfall": 0,
                "weather_code": 0,
                "wind_speed_10m": 12.0,
                "wind_gusts_10m": 22.0,
                "is_day": 1,
            }
        }

        with patch("hello_agent_self_practice.tools.weather._get_json", side_effect=[geocode_response, weather_response]):
            result = get_weather("Budapest")

        self.assertEqual("open-meteo", result["source"])
        self.assertEqual("晴朗", result["current"]["condition"])
        self.assertEqual(21.0, result["current"]["temperature_c"])

    def test_ip_lookup_tool_normalizes_success_response(self) -> None:
        api_response = {
            "status": "success",
            "query": "8.8.8.8",
            "country": "美国",
            "regionName": "California",
            "city": "Mountain View",
            "lat": 37.4,
            "lon": -122.1,
            "timezone": "America/Los_Angeles",
            "isp": "Google LLC",
            "org": "Google",
            "as": "AS15169 Google LLC",
            "mobile": False,
            "proxy": False,
            "hosting": True,
        }

        with patch("hello_agent_self_practice.tools.ip_lookup._get_json", return_value=api_response):
            result = get_ip_info("8.8.8.8")

        self.assertEqual("8.8.8.8", result["ip"])
        self.assertEqual("Mountain View", result["city"])
        self.assertTrue(result["hosting"])

    def test_google_maps_route_normalizes_compute_routes_response(self) -> None:
        response = {
            "routes": [
                {
                    "distanceMeters": 772,
                    "duration": "165s",
                    "staticDuration": "180s",
                    "localizedValues": {
                        "distance": {"text": "0.8 km"},
                        "duration": {"text": "3 min"},
                    },
                    "description": "Amphitheatre Pkwy",
                    "warnings": ["Sample warning"],
                    "polyline": {"encodedPolyline": "abc123"},
                    "legs": [
                        {
                            "distanceMeters": 772,
                            "duration": "165s",
                            "staticDuration": "180s",
                            "localizedValues": {
                                "distance": {"text": "0.8 km"},
                                "duration": {"text": "3 min"},
                            },
                            "steps": [
                                {
                                    "distanceMeters": 100,
                                    "staticDuration": "30s",
                                    "navigationInstruction": {"instructions": "向东行驶"},
                                    "travelMode": "DRIVE",
                                }
                            ],
                        }
                    ],
                }
            ],
            "geocodingResults": {
                "origin": {"placeId": "origin-id"},
                "destination": {"placeId": "destination-id"},
            },
        }

        with patch("hello_agent_self_practice.tools.google_maps_routes._post_json", return_value=response):
            result = plan_google_maps_route("1600 Amphitheatre Parkway", "Stanford University", travel_mode="开车")

        self.assertEqual("google_maps", result["source"])
        self.assertEqual("DRIVE", result["travel_mode"])
        self.assertEqual(772, result["routes"][0]["distance_meters"])
        self.assertEqual(165, result["routes"][0]["duration_seconds"])
        self.assertEqual("向东行驶", result["routes"][0]["legs"][0]["steps"][0]["instruction"])

    def test_google_maps_route_requires_key(self) -> None:
        with patch.dict(os.environ, {"google_maps_api_key": "", "GOOGLE_MAPS_API_KEY": ""}, clear=False):
            with patch("hello_agent_self_practice.tools.google_maps_routes.load_env_file", return_value=None):
                result = plan_google_maps_route("A", "B")

        self.assertIn("error", result)
        self.assertEqual("google_maps_api_key", result["missing"])

    def test_google_maps_route_parses_http_error(self) -> None:
        body = b'{"error":{"code":403,"message":"Routes API has not been used in project."}}'
        http_error = urllib.error.HTTPError(
            url="https://routes.googleapis.com/directions/v2:computeRoutes",
            code=403,
            msg="Forbidden",
            hdrs={"Content-Type": "application/json"},
            fp=BytesIO(body),
        )

        with patch.dict(os.environ, {"google_maps_api_key": "fake", "GOOGLE_MAPS_API_KEY": ""}, clear=False):
            with patch("hello_agent_self_practice.tools.google_maps_routes.load_env_file", return_value=None):
                with patch("hello_agent_self_practice.tools.google_maps_routes.urllib.request.urlopen", side_effect=http_error):
                    result = plan_google_maps_route("A", "B")

        self.assertEqual(403, result["status"])
        self.assertIn("Routes API", result["detail"])
        self.assertIn("应用限制", result["likely_fix"])

    def test_google_maps_diagnostic_redacts_key_and_uses_tool(self) -> None:
        with patch.dict(os.environ, {"google_maps_api_key": "abcd12345678wxyz", "GOOGLE_MAPS_API_KEY": ""}, clear=False):
            with patch("hello_agent_self_practice.tools.google_maps_routes.load_env_file", return_value=None):
                with patch(
                    "hello_agent_self_practice.tools.google_maps_routes.plan_google_maps_route",
                    return_value={"source": "google_maps", "routes": []},
                ):
                    result = diagnose_google_maps_routes_api()

        self.assertTrue(result["google_maps_api_key_loaded"])
        self.assertEqual("abcd...wxyz", result["google_maps_api_key_preview"])
        self.assertEqual("google_maps", result["result"]["source"])

    def test_qweather_forecast_normalizes_daily_forecast(self) -> None:
        city_response = {
            "code": "200",
            "location": [
                {
                    "name": "北京",
                    "id": "101010100",
                    "lat": "39.90499",
                    "lon": "116.40529",
                    "adm1": "北京市",
                    "country": "中国",
                    "tz": "Asia/Shanghai",
                }
            ],
        }
        forecast_response = {
            "code": "200",
            "updateTime": "2026-05-20T08:00+08:00",
            "fxLink": "https://www.qweather.com/weather/beijing-101010100.html",
            "daily": [
                {
                    "fxDate": "2026-05-20",
                    "tempMax": "26",
                    "tempMin": "16",
                    "textDay": "晴",
                    "textNight": "多云",
                    "windDirDay": "东北风",
                    "windScaleDay": "1-2",
                    "windSpeedDay": "3",
                    "windDirNight": "北风",
                    "windScaleNight": "1-2",
                    "windSpeedNight": "3",
                    "humidity": "60",
                    "precip": "0.0",
                    "pressure": "1010",
                    "vis": "25",
                    "uvIndex": "5",
                    "sunrise": "04:55",
                    "sunset": "19:26",
                    "moonPhase": "蛾眉月",
                }
            ],
            "refer": {"sources": ["QWeather"], "license": ["QWeather Developers License"]},
        }

        with patch("hello_agent_self_practice.tools.qweather_forecast._get_json", side_effect=[city_response, forecast_response]):
            result = get_qweather_forecast("北京", days=7)

        self.assertEqual("qweather", result["source"])
        self.assertEqual("7d", result["requested_days"])
        self.assertEqual("北京", result["location"]["name"])
        self.assertEqual("晴", result["daily"][0]["text_day"])

    def test_qweather_forecast_requires_key(self) -> None:
        with patch.dict(os.environ, {"qweather_api_key": "", "QWEATHER_API_KEY": ""}, clear=False):
            with patch("hello_agent_self_practice.tools.qweather_forecast.load_env_file", return_value=None):
                result = get_qweather_forecast("北京")

        self.assertIn("error", result)
        self.assertEqual("qweather_api_key", result["missing"])

    def test_qweather_forecast_requires_dedicated_host(self) -> None:
        with patch.dict(
            os.environ,
            {
                "qweather_api_key": "fake-key",
                "QWEATHER_API_KEY": "",
                "qweather_api_host": "",
                "QWEATHER_API_HOST": "",
            },
            clear=False,
        ):
            with patch("hello_agent_self_practice.tools.qweather_forecast.load_env_file", return_value=None):
                result = get_qweather_forecast("北京")

        self.assertIn("error", result)
        self.assertEqual("qweather_api_host", result["missing"])
        self.assertIn("qweather_api_host=", result["likely_fix"])

    def test_qweather_forecast_rejects_legacy_shared_host(self) -> None:
        with patch.dict(
            os.environ,
            {
                "qweather_api_key": "fake-key",
                "QWEATHER_API_KEY": "",
                "qweather_api_host": "devapi.qweather.com",
                "QWEATHER_API_HOST": "",
            },
            clear=False,
        ):
            with patch("hello_agent_self_practice.tools.qweather_forecast.load_env_file", return_value=None):
                result = get_qweather_forecast("北京")

        self.assertIn("legacy shared QWeather host", result["error"])

    def test_qweather_forecast_accepts_mixed_case_host_env_name(self) -> None:
        city_response = {"code": "200", "location": [{"name": "北京", "id": "101010100"}]}
        forecast_response = {"code": "200", "daily": [], "refer": {}}

        with patch.dict(
            os.environ,
            {
                "qweather_api_key": "fake-key",
                "QWEATHER_API_KEY": "",
                "qweather_api_host": "",
                "QWEATHER_API_HOST": "",
                "qweather_API_Host": "abc123.qweatherapi.com",
            },
            clear=False,
        ):
            with patch("hello_agent_self_practice.tools.qweather_forecast.load_env_file", return_value=None):
                with patch("hello_agent_self_practice.tools.qweather_forecast._get_json", side_effect=[city_response, forecast_response]):
                    result = get_qweather_forecast("北京")

        self.assertEqual("qweather", result["source"])

    def test_qweather_forecast_parses_http_403(self) -> None:
        body = b'{"error":{"code":403,"title":"Invalid Host","detail":"Request denied due to invalid API Host."}}'
        http_error = urllib.error.HTTPError(
            url="https://bad-host.qweatherapi.com/geo/v2/city/lookup",
            code=403,
            msg="Forbidden",
            hdrs={"Content-Type": "application/problem+json"},
            fp=BytesIO(body),
        )

        with patch.dict(
            os.environ,
            {
                "qweather_api_key": "fake-key",
                "QWEATHER_API_KEY": "",
                "qweather_api_host": "bad-host.qweatherapi.com",
                "QWEATHER_API_HOST": "",
            },
            clear=False,
        ):
            with patch("hello_agent_self_practice.tools.qweather_forecast.load_env_file", return_value=None):
                with patch("hello_agent_self_practice.tools.qweather_forecast.urllib.request.urlopen", side_effect=http_error):
                    result = get_qweather_forecast("北京")

        self.assertEqual(403, result["status"])
        self.assertIn("invalid API Host", result["detail"])
        self.assertIn("qweather_api_host", result["likely_fix"])

    def test_tavily_search_requires_key(self) -> None:
        with patch.dict(os.environ, {"TAVILY_API_KEY": ""}, clear=False):
            result = tavily_search("test")

        self.assertIn("error", result)

    def test_tavily_search_normalizes_results(self) -> None:
        response = {
            "answer": "summary",
            "results": [{"title": "A", "url": "https://example.com", "content": "content", "score": 0.9}],
        }

        with patch.dict(os.environ, {"TAVILY_API_KEY": "fake"}, clear=False):
            with patch("hello_agent_self_practice.tools.tavily_search._post_json", return_value=response):
                result = tavily_search("Budapest weather alert", max_results=2)

        self.assertEqual("tavily", result["source"])
        self.assertEqual("summary", result["answer"])
        self.assertEqual("A", result["results"][0]["title"])


if __name__ == "__main__":
    unittest.main()
