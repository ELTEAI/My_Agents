"""Tool registry used by the MCP server and local client."""

from __future__ import annotations

from typing import Any, Dict, List

from .google_maps_routes import plan_google_maps_route
from .ip_lookup import get_ip_info
from .qweather_forecast import get_qweather_forecast
from .schemas import ToolDefinition
from .tavily_search import tavily_search
from .weather import get_weather


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: Dict[str, ToolDefinition] = {}

    def register(self, tool: ToolDefinition) -> None:
        self._tools[tool.name] = tool

    def list_tools(self) -> List[Dict[str, Any]]:
        return [tool.public_schema() for tool in self._tools.values()]

    def call_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        tool = self._tools.get(name)
        if not tool:
            return {"error": f"Unknown tool: {name}"}
        try:
            return tool.handler(**arguments)
        except TypeError as exc:
            return {"error": f"Invalid arguments for {name}: {exc}"}
        except Exception as exc:
            return {"error": f"{name} failed: {exc}"}


def build_default_registry() -> ToolRegistry:
    registry = ToolRegistry()
    registry.register(
        ToolDefinition(
            name="get_weather",
            description="获取指定城市的当前天气数据，包括温度、体感温度、湿度、降水、风速和天气状况。",
            input_schema={
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "城市名称，可以是中文或英文。"},
                    "country": {"type": "string", "description": "可选国家名，用于消除同名城市歧义。"},
                },
                "required": ["city"],
            },
            handler=get_weather,
        )
    )
    registry.register(
        ToolDefinition(
            name="get_qweather_forecast",
            description="使用和风天气 QWeather 获取指定城市未来 3/7/10/15/30 天每日天气预报，城市名会先通过 GeoAPI 转 LocationID。",
            input_schema={
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "城市名、LocationID 或 经度,纬度 坐标。"},
                    "days": {"type": ["integer", "string"], "description": "预报天数，支持 3、7、10、15、30 或 3d/7d 等。"},
                    "adm": {"type": "string", "description": "可选上级行政区，用于同名城市消歧。"},
                    "country_range": {"type": "string", "description": "可选国家/地区范围，使用 ISO 3166 代码，例如 cn。"},
                    "lang": {"type": "string", "description": "语言，默认 zh。"},
                    "unit": {"type": "string", "description": "单位，m 为公制，i 为英制，默认 m。"},
                },
                "required": ["city"],
            },
            handler=get_qweather_forecast,
        )
    )
    registry.register(
        ToolDefinition(
            name="get_ip_info",
            description="查询当前公网 IP 或指定 IP 的粗略地理位置、时区、运营商和网络属性。",
            input_schema={
                "type": "object",
                "properties": {
                    "ip": {"type": "string", "description": "可选 IP 地址；为空时查询当前公网 IP。"}
                },
                "required": [],
            },
            handler=get_ip_info,
        )
    )
    registry.register(
        ToolDefinition(
            name="plan_google_maps_route",
            description="使用 Google Maps Routes API 规划路线，支持地址、经纬度、place_id，交通方式包括驾车、步行、骑车、公交等。",
            input_schema={
                "type": "object",
                "properties": {
                    "origin": {"type": "string", "description": "起点，支持地址、lat,lng 或 place_id:<id>。"},
                    "destination": {"type": "string", "description": "终点，支持地址、lat,lng 或 place_id:<id>。"},
                    "travel_mode": {
                        "type": "string",
                        "description": "交通方式：DRIVE/WALK/BICYCLE/TRANSIT/TWO_WHEELER，也支持中文如开车、步行、公交。",
                    },
                    "intermediates": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "可选途经点列表。",
                    },
                    "avoid_tolls": {"type": "boolean", "description": "驾车时是否避开收费路段。"},
                    "avoid_highways": {"type": "boolean", "description": "驾车时是否避开高速路。"},
                    "avoid_ferries": {"type": "boolean", "description": "是否避开渡轮。"},
                    "compute_alternatives": {"type": "boolean", "description": "是否计算备选路线。"},
                    "language_code": {"type": "string", "description": "返回语言，默认 zh-CN。"},
                    "region_code": {"type": "string", "description": "可选区域偏置，如 cn、tr、us。"},
                    "units": {"type": "string", "description": "单位，METRIC 或 IMPERIAL。"},
                    "departure_time": {"type": "string", "description": "可选出发时间，RFC3339 格式。"},
                    "arrival_time": {"type": "string", "description": "可选到达时间，RFC3339 格式，仅公交等场景适用。"},
                },
                "required": ["origin", "destination"],
            },
            handler=plan_google_maps_route,
        )
    )
    registry.register(
        ToolDefinition(
            name="tavily_search",
            description="使用 Tavily 进行实时网络搜索，适合查询当地预警、新闻、交通、空气质量或其他最新信息。",
            input_schema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "搜索关键词。"},
                    "max_results": {"type": "integer", "description": "返回结果数量，1 到 10。"},
                },
                "required": ["query"],
            },
            handler=tavily_search,
        )
    )
    return registry
