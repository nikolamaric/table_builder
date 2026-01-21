from django.db import models

from api.enums import FieldType


class TimestampMixin(models.Model):
    """Mixin that adds created_at and updated_at timestamps."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Table(TimestampMixin):
    """Represents a dynamically created table's metadata."""

    external_name = models.CharField(max_length=255)
    internal_name = models.CharField(max_length=255, unique=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Table(name={self.external_name}, internal={self.internal_name})"

    def __repr__(self) -> str:
        return f"<Table id={self.id} external_name={self.external_name!r}>"

    def get_raw_fields(self) -> dict[str, str]:
        """Return a mapping of field names to their types."""
        return dict(self.fields.values_list("name", "type"))


class Field(TimestampMixin):
    """Represents a field within a dynamically created table."""

    name = models.CharField(max_length=255)
    type = models.CharField(
        max_length=32,
        choices=FieldType.choices(),
        default=FieldType.STRING.value,
    )
    table = models.ForeignKey(
        Table,
        on_delete=models.CASCADE,
        related_name="fields",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["name", "table"],
                name="unique_field_name_per_table",
            )
        ]
        ordering = ["id"]

    def __str__(self) -> str:
        return f"Field(name={self.name}, type={self.type})"

    def __repr__(self) -> str:
        return f"<Field id={self.id} name={self.name!r} type={self.type!r}>"
