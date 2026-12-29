import re
from collections.abc import Mapping
from types import MappingProxyType

from .tool_registry import ToolRegistry, UnknownToolError


class ToolAccessDenied(PermissionError):
    pass


def valid_principal(principal):
    return (
        isinstance(principal, str)
        and re.fullmatch(
            r"[a-z][a-z0-9_-]{0,63}",
            principal,
        ) is not None
    )


class ToolPolicy:
    """Authorization based on trusted application identity."""

    def __init__(self, registry, grants=None):
        if not isinstance(registry, ToolRegistry):
            raise TypeError("Expected ToolRegistry")

        if grants is None:
            grants = {}

        if not isinstance(grants, Mapping):
            raise TypeError("Expected permission mapping")

        entries = {}

        for principal, names in grants.items():
            if not valid_principal(principal):
                raise ValueError("Invalid principal")

            if not isinstance(
                names, (list, tuple, set, frozenset)
            ):
                raise TypeError("Invalid tool permissions")

            approved = set()

            for name in names:
                try:
                    registry.get(name)
                except UnknownToolError:
                    raise ValueError(
                        "Unregistered permission target"
                    ) from None

                approved.add(name)

            entries[principal] = frozenset(approved)

        self._registry = registry
        self._grants = MappingProxyType(entries)

    def authorize(self, principal, name):
        if not valid_principal(principal):
            raise ToolAccessDenied("Tool access denied")

        if not isinstance(name, str):
            raise ToolAccessDenied("Tool access denied")

        allowed = self._grants.get(principal, frozenset())

        if name not in allowed:
            raise ToolAccessDenied("Tool access denied")

        try:
            return self._registry.get(name)
        except UnknownToolError:
            raise ToolAccessDenied(
                "Tool access denied"
            ) from None

    def visible_tools(self, principal):
        if not valid_principal(principal):
            return []

        allowed = self._grants.get(principal, frozenset())

        return [
            metadata
            for metadata in self._registry.describe()
            if metadata["name"] in allowed
        ]
