import re

from rest_framework import serializers

from api.enums import FieldType
from api.models import Field, Table

# Reserved Python/SQL keywords that cannot be used as field names
RESERVED_FIELD_NAMES = frozenset({
    "id", "pk", "objects", "meta", "class", "def", "return", "import",
    "from", "if", "else", "for", "while", "try", "except", "finally",
    "with", "as", "pass", "break", "continue", "and", "or", "not",
    "in", "is", "none", "true", "false", "lambda", "yield", "raise",
    "select", "insert", "update", "delete", "drop", "create", "alter",
    "table", "index", "where", "order", "group", "by", "having", "join",
    "left", "right", "inner", "outer", "on", "null", "primary", "key",
    "foreign", "references", "unique", "check", "default", "constraint",
})

# Pattern for valid field names: start with letter/underscore, followed by alphanumeric/underscore
VALID_FIELD_NAME_PATTERN = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")


def validate_field_name(field_name: str) -> None:
    """
    Validate that a field name is acceptable.

    Args:
        field_name: The field name to validate.

    Raises:
        serializers.ValidationError: If the field name is invalid.
    """
    if not field_name:
        raise serializers.ValidationError("Field name cannot be empty")

    if len(field_name) > 255:
        raise serializers.ValidationError(
            f"Field name '{field_name}' exceeds maximum length of 255 characters"
        )

    if not VALID_FIELD_NAME_PATTERN.match(field_name):
        raise serializers.ValidationError(
            f"Field name '{field_name}' is invalid. "
            "Field names must start with a letter or underscore and contain only "
            "letters, numbers, and underscores."
        )

    if field_name.lower() in RESERVED_FIELD_NAMES:
        raise serializers.ValidationError(
            f"Field name '{field_name}' is a reserved keyword and cannot be used"
        )


def get_dynamic_serializer_class(dynamic_model):
    """
    Create a serializer class for a dynamic model.

    Args:
        dynamic_model: The dynamically created model class.

    Returns:
        A ModelSerializer subclass for the dynamic model.
    """

    class DynamicTableSerializer(serializers.ModelSerializer):
        class Meta:
            model = dynamic_model
            fields = "__all__"

    return DynamicTableSerializer


class CreateDynamicTableSerializer(serializers.Serializer):
    """Serializer for creating or updating dynamic tables."""

    name = serializers.CharField(max_length=255, required=True)
    fields = serializers.DictField(
        child=serializers.CharField(),
        required=True,
        allow_empty=False,
    )

    def validate_name(self, value: str) -> str:
        """Validate the table name."""
        if not value.strip():
            raise serializers.ValidationError("Table name cannot be empty or whitespace")
        return value.strip()

    def validate_fields(self, value: dict) -> dict:
        """Validate field definitions."""
        if not value:
            raise serializers.ValidationError("At least one field is required")

        valid_types = FieldType.values()
        errors = []

        for field_name, field_type in value.items():
            # Validate field name
            try:
                validate_field_name(field_name)
            except serializers.ValidationError as e:
                errors.append(str(e.detail[0]))
                continue

            # Validate field type
            if field_type not in valid_types:
                errors.append(
                    f"Field type '{field_type}' for field '{field_name}' is not supported. "
                    f"Supported types: {', '.join(valid_types)}"
                )

        if errors:
            raise serializers.ValidationError(errors)

        return value


class TableSerializer(serializers.ModelSerializer):
    """Serializer for Table model."""

    class Meta:
        model = Table
        fields = ["id", "external_name", "internal_name", "created_at", "updated_at"]
        read_only_fields = ["id", "internal_name", "created_at", "updated_at"]


class FieldSerializer(serializers.ModelSerializer):
    """Serializer for Field model."""

    class Meta:
        model = Field
        fields = ["name", "type"]


class DynamicTableInfoSerializer(serializers.Serializer):
    """Serializer for table info responses."""

    table = TableSerializer()
    fields = FieldSerializer(many=True)
