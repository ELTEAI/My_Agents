"""Minimal JSON-RPC MCP-style server for self-defined tools.

The server supports line-delimited JSON-RPC requests over stdio:
- initialize
- tools/list
- tools/call
"""

from __future__ import annotations

import json
import sys
from typing import Any, Dict

from ..tools import build_default_registry


class MCPServer:
    def __init__(self) -> None:
        self.registry = build_default_registry()

    def handle(self, request: Dict[str, Any]) -> Dict[str, Any]:
        request_id = request.get("id")
        method = request.get("method")
        params = request.get("params") or {}

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "serverInfo": {"name": "hello-agent-self-practice-mcp", "version": "0.1.0"},
                    "capabilities": {"tools": {}},
                },
            }

        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": request_id, "result": {"tools": self.registry.list_tools()}}

        if method == "tools/call":
            name = params.get("name", "")
            arguments = params.get("arguments") or {}
            result = self.registry.call_tool(name, arguments)
            is_error = "error" in result
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}],
                    "isError": is_error,
                },
            }

        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }


def run_stdio() -> None:
    server = MCPServer()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
            response = server.handle(request)
        except Exception as exc:
            response = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32000, "message": str(exc)},
            }
        print(json.dumps(response, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    run_stdio()

