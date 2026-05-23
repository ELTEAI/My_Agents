"""Common tool data structures."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict


JSONDict = Dict[str, Any]


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    description: str
    input_schema: JSONDict
    handler: Callable[..., JSONDict]

    def public_schema(self) -> JSONDict:
        return {
            "name": self.name,
            "description": self.description,
            "inputSchema": self.input_schema,
        }

