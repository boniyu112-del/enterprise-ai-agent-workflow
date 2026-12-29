from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType


class InvalidToolArguments(ValueError):
    pass


@dataclass(frozen=True)
class FieldRule:
    kind: type
    minimum: int | None = None
    maximum: int | None = None

    def __post_init__(self):
        if self.kind not in (str, int, bool):
            raise ValueError("Unsupported field type")

        for bound in (self.minimum, self.maximum):
            if bound is not None and type(bound) is not int:
                raise ValueError("Invalid field bound")

        if self.kind is bool:
            if self.minimum is not None or self.maximum is not None:
                raise ValueError("Boolean bounds unsupported")

        if self.kind is str:
            for bound in (self.minimum, self.maximum):
                if bound is not None and bound < 0:
                    raise ValueError("Invalid string length")

        if self.minimum is not None and self.maximum is not None:
            if self.minimum > self.maximum:
                raise ValueError("Invalid field range")

    def validate(self, value):
        if type(value) is not self.kind:
            raise InvalidToolArguments("Invalid tool arguments")

        if self.kind is bool:
            return value

        measured = len(value) if self.kind is str else value

        if self.minimum is not None and measured < self.minimum:
            raise InvalidToolArguments("Invalid tool arguments")

        if self.maximum is not None and measured > self.maximum:
            raise InvalidToolArguments("Invalid tool arguments")

        return value


class ArgumentSchema:

    def __init__(self, fields):
        if not isinstance(fields, Mapping):
            raise TypeError("Expected field mapping")

        entries = {}

        for name, rule in fields.items():
            if type(name) is not str or not name:
                raise ValueError("Invalid field name")

            if not isinstance(rule, FieldRule):
                raise TypeError("Expected FieldRule")

            entries[name] = rule

        self._fields = MappingProxyType(entries)

    def validate(self, arguments):
        if type(arguments) is not dict:
            raise InvalidToolArguments("Invalid tool arguments")

        if set(arguments) != set(self._fields):
            raise InvalidToolArguments("Invalid tool arguments")

        return {
            name: rule.validate(arguments[name])
            for name, rule in self._fields.items()
        }
