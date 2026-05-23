"""MCP clients used by the agent."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..config import PROJECT_ROOT
from ..tools import build_default_registry


class LocalMCPClient:
    """In-process client with the same shape as the stdio MCP client."""

    def __init__(self) -> None:
        self.registry = build_default_registry()

    def list_tools(self) -> List[Dict[str, Any]]:
        return self.registry.list_tools()

    def call_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        return self.registry.call_tool(name, arguments)


class StdioMCPClient:
    """Tiny JSON-RPC stdio client for this project's MCP server."""

    def __init__(self, command: Optional[List[str]] = None, cwd: Optional[Path] = None) -> None:
        default_code = (
            "import sys; "
            f"sys.path.insert(0, {str(PROJECT_ROOT / 'src')!r}); "
            "from hello_agent_self_practice.mcp.server import run_stdio; "
            "run_stdio()"
        )
        self.command = command or [sys.executable, "-c", default_code]
        self.cwd = cwd
        self._request_id = 0
        self._process: Optional[subprocess.Popen[str]] = None

    def __enter__(self) -> "StdioMCPClient":
        self.start()
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        self.close()

    def start(self) -> None:
        if self._process:
            return
        self._process = subprocess.Popen(
            self.command,
            cwd=str(self.cwd) if self.cwd else None,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        self._request("initialize", {})

    def close(self) -> None:
        if not self._process:
            return
        process = self._process
        self._process = None

        if process.stdin and not process.stdin.closed:
            process.stdin.close()

        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=1)

        for stream in (process.stdout, process.stderr):
            if stream and not stream.closed:
                stream.close()

    def list_tools(self) -> List[Dict[str, Any]]:
        response = self._request("tools/list", {})
        return response.get("result", {}).get("tools", [])

    def call_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        response = self._request("tools/call", {"name": name, "arguments": arguments})
        content = response.get("result", {}).get("content", [])
        if not content:
            return {"error": "MCP response contained no content"}
        return json.loads(content[0].get("text", "{}"))

    def _request(self, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        if not self._process or not self._process.stdin or not self._process.stdout:
            raise RuntimeError("MCP client is not started")

        self._request_id += 1
        payload = {"jsonrpc": "2.0", "id": self._request_id, "method": method, "params": params}
        self._process.stdin.write(json.dumps(payload, ensure_ascii=False) + "\n")
        self._process.stdin.flush()
        line = self._process.stdout.readline()
        if not line:
            raise RuntimeError("MCP server closed stdout")
        response = json.loads(line)
        if "error" in response:
            raise RuntimeError(response["error"].get("message", "MCP error"))
        return response
