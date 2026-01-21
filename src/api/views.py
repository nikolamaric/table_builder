import logging

from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from api.serializers import (
    CreateDynamicTableSerializer,
    DynamicTableInfoSerializer,
    get_dynamic_serializer_class,
)
from api.utils import (
    DynamicModel,
    DynamicModelError,
    TableNotFoundError,
    create_dynamic_model_by_table_id,
    get_table_or_raise,
    update_fields_in_dynamic_model,
)

logger = logging.getLogger(__name__)


class StandardResultsSetPagination(PageNumberPagination):
    """Standard pagination for list endpoints."""

    page_size = 100
    page_size_query_param = "page_size"
    max_page_size = 1000


class DynamicTableCreateView(APIView):
    """Create a new dynamic table."""

    def post(self, request):
        """
        Create a new dynamic table with the specified fields.

        Request body:
            - name: The external name for the table
            - fields: Dictionary mapping field names to their types

        Returns:
            201: Table created successfully with table info
            400: Validation error or creation failed
        """
        serializer = CreateDynamicTableSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                data={"error": "Validation failed", "details": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        table_name = serializer.validated_data["name"]
        fields = serializer.validated_data["fields"]

        try:
            table = DynamicModel(raw_fields=fields).create_table(external_name=table_name)
            logger.info(f"Created dynamic table '{table_name}' with id {table.id}")
        except DynamicModelError as e:
            logger.error(f"Failed to create table '{table_name}': {e}")
            return Response(
                data={"error": "Failed to create table", "details": str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        response_data = DynamicTableInfoSerializer({
            "table": table,
            "fields": table.fields.all(),
        }).data

        return Response(data=response_data, status=status.HTTP_201_CREATED)


class DynamicTableUpdateView(APIView):
    """Update an existing dynamic table by adding new fields."""

    def put(self, request, table_id):
        """
        Add new fields to an existing dynamic table.

        Path parameters:
            - table_id: The ID of the table to update

        Request body:
            - fields: Dictionary mapping new field names to their types

        Returns:
            200: Table updated successfully with updated table info
            400: Validation error or update failed
            404: Table not found
        """
        try:
            table = get_table_or_raise(table_id)
        except TableNotFoundError as e:
            return Response(
                data={"error": str(e)},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = CreateDynamicTableSerializer(data=request.data, partial=True)

        if not serializer.is_valid():
            return Response(
                data={"error": "Validation failed", "details": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        fields = serializer.validated_data.get("fields")
        if not fields:
            return Response(
                data={"error": "No fields provided for update"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            update_fields_in_dynamic_model(table=table, field_mappings=fields)
            logger.info(f"Updated dynamic table id={table_id} with new fields")
        except DynamicModelError as e:
            logger.error(f"Failed to update table id={table_id}: {e}")
            return Response(
                data={"error": "Failed to update table", "details": str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Refresh to get updated fields
        table.refresh_from_db()
        response_data = DynamicTableInfoSerializer({
            "table": table,
            "fields": table.fields.all(),
        }).data

        return Response(data=response_data, status=status.HTTP_200_OK)


class DynamicTableRowCreateView(APIView):
    """Create a new row in a dynamic table."""

    def post(self, request, table_id):
        """
        Insert a new row into a dynamic table.

        Path parameters:
            - table_id: The ID of the table to insert into

        Request body:
            - Field values matching the table schema

        Returns:
            201: Row created successfully
            400: Validation error
            404: Table not found
        """
        try:
            get_table_or_raise(table_id)
        except TableNotFoundError as e:
            return Response(
                data={"error": str(e)},
                status=status.HTTP_404_NOT_FOUND,
            )

        dynamic_model_type = create_dynamic_model_by_table_id(table_id=table_id)
        serializer_class = get_dynamic_serializer_class(dynamic_model=dynamic_model_type)
        serializer = serializer_class(data=request.data)

        if not serializer.is_valid():
            return Response(
                data={"error": "Validation failed", "details": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        instance = dynamic_model_type.objects.create(**serializer.validated_data)
        logger.info(f"Created row id={instance.id} in table id={table_id}")

        return Response(
            data={"id": instance.id, "message": "Row created successfully"},
            status=status.HTTP_201_CREATED,
        )


class DynamicTableRowListView(APIView):
    """List all rows in a dynamic table with pagination."""

    pagination_class = StandardResultsSetPagination

    def get(self, request, table_id):
        """
        Retrieve all rows from a dynamic table.

        Path parameters:
            - table_id: The ID of the table to retrieve rows from

        Query parameters:
            - page: Page number (default: 1)
            - page_size: Number of items per page (default: 100, max: 1000)

        Returns:
            200: Paginated list of rows
            404: Table not found
        """
        try:
            get_table_or_raise(table_id)
        except TableNotFoundError as e:
            return Response(
                data={"error": str(e)},
                status=status.HTTP_404_NOT_FOUND,
            )

        dynamic_model_type = create_dynamic_model_by_table_id(table_id=table_id)
        queryset = dynamic_model_type.objects.all().order_by("id")

        # Apply pagination
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(queryset, request)

        serializer_class = get_dynamic_serializer_class(dynamic_model=dynamic_model_type)

        if page is not None:
            serializer = serializer_class(page, many=True)
            return paginator.get_paginated_response(serializer.data)

        # Fallback if pagination is disabled
        serializer = serializer_class(queryset, many=True)
        return Response(data=serializer.data, status=status.HTTP_200_OK)
