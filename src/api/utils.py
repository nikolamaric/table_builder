import logging
import uuid

from django.db import connection, models, transaction

from api.enums import FieldType
from api.models import Field, Table

logger = logging.getLogger(__name__)


class DynamicModelError(Exception):
    """Base exception for dynamic model operations."""

    pass


class TableNotFoundError(DynamicModelError):
    """Raised when a table cannot be found."""

    pass


class FieldCreationError(DynamicModelError):
    """Raised when field creation fails."""

    pass


class DynamicModel:
    """
    Handles creation and modification of dynamic database tables.

    This class provides functionality to create Django models at runtime,
    persist their metadata, and execute schema migrations.
    """

    APP_LABEL = "api"
    DYNAMIC_TABLE_PREFIX = "dynamic_table"
    MODULE = "api.models"

    FIELD_TYPE_MAPPING: dict[str, type[models.Field]] = {
        FieldType.STRING.value: models.CharField,
        FieldType.INTEGER.value: models.IntegerField,
        FieldType.FLOAT.value: models.FloatField,
        FieldType.BOOLEAN.value: models.BooleanField,
    }

    def __init__(self, raw_fields: dict[str, str]):
        """
        Initialize with raw field definitions.

        Args:
            raw_fields: Dictionary mapping field names to their type strings.
        """
        self.raw_fields = raw_fields
        self.mapped_fields = self._map_field_types(raw_fields)

    def _map_field_types(self, raw_fields_dict: dict[str, str]) -> dict[str, models.Field]:
        """
        Map raw field type strings to Django model field instances.

        Args:
            raw_fields_dict: Dictionary mapping field names to type strings.

        Returns:
            Dictionary mapping field names to Django field instances.
        """
        mapped_fields = {}

        for field_name, field_type in raw_fields_dict.items():
            field_class = self.FIELD_TYPE_MAPPING.get(field_type)
            if field_class is None:
                raise ValueError(f"Unsupported field type: {field_type}")

            if field_class == models.CharField:
                mapped_fields[field_name] = field_class(max_length=255)
            else:
                mapped_fields[field_name] = field_class()

        return mapped_fields

    def _generate_internal_name(self) -> str:
        """
        Generate a unique internal name for the table.

        Uses UUID to ensure uniqueness and prevent race conditions.

        Returns:
            A unique internal table name.
        """
        unique_id = uuid.uuid4().hex[:8]
        return f"{self.DYNAMIC_TABLE_PREFIX}_{unique_id}"

    def create_dynamic_model(self, internal_name: str) -> type[models.Model]:
        """
        Create a new Django model class dynamically.

        Args:
            internal_name: The internal name to use for the model.

        Returns:
            A dynamically created Django model class.
        """

        class Meta:
            app_label = self.APP_LABEL

        attrs = {
            "Meta": Meta,
            "__module__": self.MODULE,
            **self.mapped_fields,
        }

        return type(internal_name, (models.Model,), attrs)

    def _create_table_record(self, external_name: str) -> Table:
        """
        Create a Table record in the database.

        Args:
            external_name: The user-facing name for the table.

        Returns:
            The created Table instance.
        """
        internal_name = self._generate_internal_name()
        table = Table.objects.create(
            external_name=external_name,
            internal_name=internal_name,
        )
        logger.info(f"Created table record: {table.internal_name} ({external_name})")
        return table

    def _create_field_records(self, table: Table) -> list[Field]:
        """
        Create Field records for a table using bulk creation.

        Args:
            table: The Table instance to create fields for.

        Returns:
            List of created Field instances.
        """
        fields = [
            Field(name=field_name, type=field_type, table=table)
            for field_name, field_type in self.raw_fields.items()
        ]
        created_fields = Field.objects.bulk_create(fields)
        logger.info(f"Created {len(created_fields)} field(s) for table {table.internal_name}")
        return created_fields

    @transaction.atomic
    def create_table(self, external_name: str) -> Table:
        """
        Create a new dynamic table with its fields.

        This method:
        1. Creates the Table metadata record
        2. Creates Field records for each field
        3. Creates the actual database table via schema migration

        Args:
            external_name: The user-facing name for the table.

        Returns:
            The created Table instance.

        Raises:
            DynamicModelError: If table creation fails.
        """
        try:
            table = self._create_table_record(external_name)
            self._create_field_records(table)

            model_class = self.create_dynamic_model(internal_name=table.internal_name)

            with connection.schema_editor() as schema_editor:
                schema_editor.create_model(model_class)

            logger.info(f"Successfully created dynamic table: {table.internal_name}")
            return table

        except Exception as e:
            logger.error(f"Failed to create dynamic table: {e}")
            raise DynamicModelError(f"Failed to create table: {e}") from e

    @transaction.atomic
    def add_field(self, table: Table, field_name: str, field_type: str) -> Field:
        """
        Add a new field to an existing dynamic table.

        Args:
            table: The Table instance to add the field to.
            field_name: Name of the new field.
            field_type: Type string for the new field.

        Returns:
            The created Field instance.

        Raises:
            FieldCreationError: If field creation fails.
        """
        try:
            field_class = self.FIELD_TYPE_MAPPING.get(field_type)
            if field_class is None:
                raise ValueError(f"Unsupported field type: {field_type}")

            # New fields must allow null for backward compatibility with existing rows
            if field_class == models.CharField:
                field_instance = field_class(max_length=255, null=True)
            else:
                field_instance = field_class(null=True)

            model_class = self.create_dynamic_model(table.internal_name)
            field_instance.contribute_to_class(model_class, field_name)

            model_field = model_class._meta.get_field(field_name)

            with connection.schema_editor() as schema_editor:
                schema_editor.add_field(model_class, model_field)

            field_record = Field.objects.create(
                name=field_name,
                type=field_type,
                table=table,
            )

            logger.info(f"Added field '{field_name}' to table {table.internal_name}")
            return field_record

        except Exception as e:
            logger.error(f"Failed to add field '{field_name}' to table {table.internal_name}: {e}")
            raise FieldCreationError(f"Failed to add field '{field_name}': {e}") from e


def get_table_or_raise(table_id: int) -> Table:
    """
    Retrieve a Table by ID or raise TableNotFoundError.

    Args:
        table_id: The ID of the table to retrieve.

    Returns:
        The Table instance.

    Raises:
        TableNotFoundError: If no table exists with the given ID.
    """
    try:
        return Table.objects.get(id=table_id)
    except Table.DoesNotExist:
        raise TableNotFoundError(f"Table with id {table_id} does not exist")


def create_dynamic_model_by_table_id(table_id: int) -> type[models.Model]:
    """
    Create a dynamic model class from a table's metadata.

    Args:
        table_id: The ID of the table.

    Returns:
        A dynamically created Django model class.

    Raises:
        TableNotFoundError: If no table exists with the given ID.
    """
    table = get_table_or_raise(table_id)
    table_fields = table.get_raw_fields()

    dynamic_model = DynamicModel(raw_fields=table_fields)
    return dynamic_model.create_dynamic_model(internal_name=table.internal_name)


def update_fields_in_dynamic_model(table: Table, field_mappings: dict[str, str]) -> list[Field]:
    """
    Add new fields to an existing dynamic table.

    Only fields that don't already exist on the table will be added.

    Args:
        table: The Table instance to update.
        field_mappings: Dictionary mapping new field names to their types.

    Returns:
        List of newly created Field instances.

    Raises:
        FieldCreationError: If any field creation fails.
    """
    existing_fields = set(table.get_raw_fields().keys())
    dynamic_model = DynamicModel(raw_fields=table.get_raw_fields())

    created_fields = []
    for field_name, field_type in field_mappings.items():
        if field_name not in existing_fields:
            field = dynamic_model.add_field(table, field_name, field_type)
            created_fields.append(field)

    return created_fields
