from enum import Enum


class FieldType(str, Enum):
    """Supported field types for dynamic tables."""

    STRING = "str"
    INTEGER = "int"
    FLOAT = "float"
    BOOLEAN = "bool"

    @classmethod
    def choices(cls) -> list[tuple[str, str]]:
        """Return choices for Django model field."""
        return [(member.value, member.name) for member in cls]

    @classmethod
    def values(cls) -> list[str]:
        """Return list of all valid values."""
        return [member.value for member in cls]
