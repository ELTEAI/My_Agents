"""Project configuration and lightweight .env loading."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ENV_PATH = PROJECT_ROOT / ".env"


def load_env_file(path: Path = DEFAULT_ENV_PATH) -> None:
    """Load simple KEY=VALUE entries without overriding existing environment values."""
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def get_env_value(*names: str, default: str = "") -> str:
    """Read an environment value by exact name first, then case-insensitive aliases."""
    for name in names:
        value = os.getenv(name)
        if value not in (None, ""):
            return value

    wanted = {name.lower() for name in names}
    for key, value in os.environ.items():
        if key.lower() in wanted and value not in (None, ""):
            return value
    return default


@dataclass(frozen=True)
class Settings:
    api_key: str
    base_url: str
    model_id: str
    tavily_api_key: str
    qweather_api_key: str
    qweather_api_host: str
    google_maps_api_key: str
    llm_timeout: int = 60

    @classmethod
    def from_env(cls) -> "Settings":
        load_env_file()
        timeout_raw = os.getenv("LLM_TIMEOUT", "60").strip() or "60"
        try:
            timeout = int(timeout_raw)
        except ValueError:
            timeout = 60

        return cls(
            api_key=os.getenv("API_KEY", ""),
            base_url=os.getenv("BASE_URL", ""),
            model_id=os.getenv("MODEL_ID", ""),
            tavily_api_key=os.getenv("TAVILY_API_KEY", ""),
            qweather_api_key=get_env_value("qweather_api_key", "QWEATHER_API_KEY"),
            qweather_api_host=get_env_value("qweather_api_host", "QWEATHER_API_HOST"),
            google_maps_api_key=get_env_value("google_maps_api_key", "GOOGLE_MAPS_API_KEY"),
            llm_timeout=timeout,
        )

    def validate_llm(self) -> None:
        missing = [
            name
            for name, value in {
                "API_KEY": self.api_key,
                "BASE_URL": self.base_url,
                "MODEL_ID": self.model_id,
            }.items()
            if not value
        ]
        if missing:
            joined = ", ".join(missing)
            raise RuntimeError(f"Missing LLM configuration in .env: {joined}")
