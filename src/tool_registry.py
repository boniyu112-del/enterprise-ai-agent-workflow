import re
from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from typing import Callable


class ToolRisk(str, Enum):
    READ_ONLY = "read_only"
    APPROVAL_REQUIRED = "approval_required"


class UnknownToolError(LookupError):
    pass


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    risk: ToolRisk
    handler: Callable

    def __post_init__(self):
        if not isinstance(self.name, str):
            raise ValueError("Invalid tool name")

        if not re.fullmatch(
            r"[a-z][a-z0-9_]{0,63}",
            self.name,
        ):
            raise ValueError("Invalid tool name")

        if not isinstance(self.description, str):
            raise ValueError("Invalid description")

        if not self.description.strip():
            raise ValueError("Invalid description")

        if not isinstance(self.risk, ToolRisk):
            raise ValueError("Invalid tool risk")

        if not callable(self.handler):
            raise TypeError("Invalid tool handler")


class ToolRegistry:

    def __init__(self, tools=()):
        entries = {}

        for tool in tools:
            if not isinstance(tool, ToolSpec):
                raise TypeError("Expected ToolSpec")

            if tool.name in entries:
                raise ValueError("Duplicate tool name")

            entries[tool.name] = tool

        self._tools = MappingProxyType(entries)

    def get(self, name):
        if not isinstance(name, str):
            raise UnknownToolError("Unknown tool")

        try:
            return self._tools[name]
        except KeyError:
            raise UnknownToolError("Unknown tool") from None

    def names(self):
        return tuple(sorted(self._tools))

    def describe(self):
        return [
            {
                "name": tool.name,
                "description": tool.description,
                "risk": tool.risk.value,
            }
            for tool in (
                self._tools[name]
                for name in self.names()
            )
        ]
