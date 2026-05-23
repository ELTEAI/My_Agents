"""Small Bark push client used by scheduled and manual scripts."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Dict, Optional

from hello_agent_self_practice.config import get_env_value, load_env_file


DEFAULT_BARK_SERVER_URL = "https://api.day.app"


class BarkConfigurationError(RuntimeError):
    """Raised when Bark push configuration is missing or invalid."""


@dataclass(frozen=True)
class BarkConfig:
    server_url: str
    device_key: str
    group: str = "daily-weather"
    level: str = "timeSensitive"
    timeout: int = 15

    @property
    def endpoint(self) -> str:
        return f"{self.server_url.rstrip('/')}/{urllib.parse.quote(self.device_key, safe='')}"

    @property
    def redacted_endpoint(self) -> str:
        return f"{self.server_url.rstrip('/')}/{redact_secret(self.device_key)}"


def redact_secret(value: str) -> str:
    value = value.strip()
    if not value:
        return ""
    if len(value) <= 8:
        return "***"
    return f"{value[:4]}...{value[-4:]}"


def _parse_timeout(value: str, default: int = 15) -> int:
    try:
        timeout = int(value)
    except (TypeError, ValueError):
        return default
    return timeout if timeout > 0 else default


def _normalize_server_url(value: str) -> str:
    server_url = (value or DEFAULT_BARK_SERVER_URL).strip().rstrip("/")
    if not server_url:
        server_url = DEFAULT_BARK_SERVER_URL
    if not server_url.startswith(("http://", "https://")):
        server_url = f"https://{server_url}"
    return server_url


def _device_key_from_push_url(push_url: str) -> tuple[str, str]:
    parsed = urllib.parse.urlsplit(push_url.strip())
    if not parsed.scheme or not parsed.netloc:
        raise BarkConfigurationError("bark_push_url must be a full URL, for example https://api.day.app/<device_key>")

    parts = [urllib.parse.unquote(part) for part in parsed.path.split("/") if part]
    if not parts:
        raise BarkConfigurationError("bark_push_url does not contain a device key")
    if parts[0] == "push":
        raise BarkConfigurationError("bark_push_url points to /push; configure bark_device_key instead")

    server_url = f"{parsed.scheme}://{parsed.netloc}"
    return server_url, parts[0]


def load_bark_config() -> BarkConfig:
    """Load Bark configuration from .env or process environment.

    Supported forms:
    - bark_push_url=https://api.day.app/<device_key>
    - bark_device_key=<device_key> plus optional bark_server_url=https://api.day.app
    """
    load_env_file()

    push_url = get_env_value("bark_push_url", "BARK_PUSH_URL").strip()
    device_key = get_env_value("bark_device_key", "BARK_DEVICE_KEY").strip()
    server_url = get_env_value("bark_server_url", "BARK_SERVER_URL", default=DEFAULT_BARK_SERVER_URL).strip()

    if push_url:
        parsed_server_url, parsed_key = _device_key_from_push_url(push_url)
        server_url = server_url or parsed_server_url
        if server_url == DEFAULT_BARK_SERVER_URL:
            server_url = parsed_server_url
        device_key = device_key or parsed_key

    if not device_key:
        raise BarkConfigurationError("Missing Bark configuration: set bark_push_url or bark_device_key in .env")

    return BarkConfig(
        server_url=_normalize_server_url(server_url),
        device_key=device_key,
        group=get_env_value("bark_group", "BARK_GROUP", default="daily-weather") or "daily-weather",
        level=get_env_value("bark_level", "BARK_LEVEL", default="timeSensitive") or "timeSensitive",
        timeout=_parse_timeout(get_env_value("bark_timeout", "BARK_TIMEOUT", default="15")),
    )


def _read_error_body(error: urllib.error.HTTPError) -> Dict[str, Any]:
    try:
        payload = error.read()
        if payload:
            decoded = payload.decode("utf-8")
            parsed = json.loads(decoded)
            return parsed if isinstance(parsed, dict) else {"raw": parsed}
    except Exception:
        pass
    return {}


def _post_json(endpoint: str, payload: Dict[str, Any], timeout: int) -> Dict[str, Any]:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        endpoint,
        data=data,
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "Accept": "application/json",
            "User-Agent": "hello-agent-self-practice/0.1",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8")
            return json.loads(body) if body else {"code": response.status, "message": "empty response"}
    except urllib.error.HTTPError as exc:
        return {
            "error": f"Bark request failed with HTTP {exc.code}",
            "error_type": "bark_http_error",
            "status": exc.code,
            "raw": _read_error_body(exc),
        }
    except urllib.error.URLError as exc:
        return {
            "error": f"Bark request failed: {exc.reason}",
            "error_type": "bark_network_error",
        }


def push_bark(
    title: str,
    body: str,
    *,
    subtitle: str = "",
    group: Optional[str] = None,
    level: Optional[str] = None,
    sound: Optional[str] = None,
    url: Optional[str] = None,
    icon: Optional[str] = None,
    badge: Optional[int] = None,
    config: Optional[BarkConfig] = None,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """Push one notification through Bark."""
    config = config or load_bark_config()
    payload: Dict[str, Any] = {
        "title": title.strip() or "通知",
        "body": body.strip(),
        "group": group or config.group,
        "level": level or config.level,
    }
    if subtitle:
        payload["subtitle"] = subtitle
    if sound:
        payload["sound"] = sound
    if url:
        payload["url"] = url
    if icon:
        payload["icon"] = icon
    if badge is not None:
        payload["badge"] = badge

    if dry_run:
        return {
            "dry_run": True,
            "endpoint": config.redacted_endpoint,
            "payload": payload,
        }

    result = _post_json(config.endpoint, payload, timeout=config.timeout)
    result.setdefault("endpoint", config.redacted_endpoint)
    return result

