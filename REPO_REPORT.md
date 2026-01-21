# Repository Report: Dynamic Table Builder

## Project Overview

**Dynamic Table Builder** is a Django-based REST API that enables users to dynamically create and manage database tables without defining a fixed schema at development time. Users can:

- Create tables with custom field types at runtime
- Add new fields to existing tables
- Insert rows into dynamically created tables
- Retrieve all rows from dynamic tables

The application demonstrates advanced Django patterns for handling schema-less/dynamic data structures.

---

## Technology Stack

| Category | Technology |
|----------|------------|
| Framework | Django 4.1.7 |
| API | Django REST Framework 3.14.0 |
| Database | PostgreSQL (psycopg2 2.9.5) |
| ASGI Server | Daphne 4.0.0 |
| Container | Docker & Docker Compose |
| Python | 3.11 |
| Code Quality | Black, isort, Flake8 |

---

## Directory Structure

```
table_builder/
├── .dockerignore                    # Docker build ignore rules
├── .gitignore                       # Git ignore patterns
├── Dockerfile                       # Docker image definition
├── docker-compose.yml               # Docker Compose configuration
├── README.md                        # Project documentation with API endpoints
├── pyproject.toml                   # Black and isort configuration
├── requirements.txt                 # Python dependencies
├── setup.cfg                        # Flake8 linting configuration
└── src/
    ├── manage.py                    # Django management script
    ├── table_builder/               # Main Django project
    │   ├── __init__.py
    │   ├── settings.py              # Django settings/configuration
    │   ├── urls.py                  # Root URL routing
    │   ├── asgi.py                  # ASGI application entry point
    │   └── wsgi.py                  # WSGI application entry point
    └── api/                         # Main API application
        ├── __init__.py
        ├── admin.py                 # Django admin configuration
        ├── apps.py                  # App configuration
        ├── enums.py                 # Type enumeration definitions
        ├── models.py                # Database models (Table, Field)
        ├── serializers.py           # DRF serializers
        ├── urls.py                  # API URL routing
        ├── utils.py                 # Core DynamicModel utility class
        ├── views.py                 # API views (4 endpoint handlers)
        ├── tests.py                 # Test file (placeholder)
        └── migrations/
            ├── __init__.py
            └── 0001_initial.py      # Initial migration
```

---

## API Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/api/table` | Create a new dynamic table |
| PUT | `/api/table/:id` | Add fields to existing table |
| POST | `/api/table/:id/row` | Insert a row into a table |
| GET | `/api/table/:id/rows` | Retrieve all rows from a table |

---

## Supported Field Types

| Type | Django Field | Notes |
|------|-------------|-------|
| `str` | CharField | max_length=255 |
| `int` | IntegerField | - |
| `float` | FloatField | - |
| `bool` | BooleanField | - |

---

## Key Components

### Data Models (`src/api/models.py`)

**Table Model:**
- `external_name`: User-friendly table name
- `internal_name`: Unique system-generated name (e.g., `dynamic_table_1`)
- `get_raw_fields()`: Returns dict of field name to type mappings

**Field Model:**
- `name`: Field name
- `type`: Field type (str, int, float, bool)
- `table`: Foreign key to Table
- Constraint: Unique together (name, table)

### DynamicModel Utility (`src/api/utils.py`)

The core component that enables dynamic model creation:

- Uses Python's `type()` function to create Django models at runtime
- Integrates with Django's schema editor for DDL operations
- Supports adding fields to existing tables with null=True for backward compatibility

### Serializers (`src/api/serializers.py`)

- `CreateDynamicTableSerializer`: Validates table creation/update requests
- `get_dynamic_serializer_class()`: Factory function for generating dynamic serializers
- `DynamicTableInfoSerializer`: Composite serializer for table metadata

---

## Architecture Patterns

1. **Dynamic Model Generation (Runtime Schema)**
   - Uses Python's `type()` to create Django models at runtime
   - Models are generated based on user input, not defined in code

2. **Metadata-Driven Design**
   - Static `Table` and `Field` models track schema metadata
   - Dynamic models are reconstructed from metadata when needed

3. **Transaction Management**
   - Uses `@transaction.atomic` decorator for atomic operations
   - Ensures consistency between metadata and schema changes

4. **Schema Editor Integration**
   - Uses Django's `connection.schema_editor()` context manager
   - Directly executes DDL operations (CREATE TABLE, ALTER TABLE)

5. **Serializer Factory Pattern**
   - `get_dynamic_serializer_class()` creates serializers dynamically
   - Each table gets a custom serializer matching its fields

6. **RESTful API Design**
   - Standard HTTP methods (POST, PUT, GET)
   - Semantic URL paths with resource IDs
   - JSON request/response bodies
   - Appropriate HTTP status codes

---

## Configuration Files

| File | Purpose |
|------|---------|
| `pyproject.toml` | Black formatter config (120 char line) + isort config |
| `setup.cfg` | Flake8 linter config (120 char max line) |
| `requirements.txt` | Python dependencies (4 packages) |
| `docker-compose.yml` | Infrastructure: PostgreSQL + Django app |
| `Dockerfile` | Python 3.11 image with pip install |

---

## Development Setup

The project uses Docker Compose for development:

```bash
docker-compose up
```

This will:
1. Start a PostgreSQL database on port 5432
2. Run migrations automatically
3. Start the Django development server on port 8000

---

## Production Considerations

### Security (Requires Hardening)
- DEBUG=True in settings (should be False in production)
- SECRET_KEY is hardcoded (should use environment variable)
- ALLOWED_HOSTS=["*"] is permissive (should be restricted)

### Testing
- `tests.py` exists but is empty (placeholder only)
- No test coverage currently

### Scalability Considerations
- No caching layer implemented
- No rate limiting configured
- No pagination on row retrieval endpoint

### Deployment
- Docker-ready
- ASGI/WSGI support configured (Daphne)
- Environment variables supported for database credentials

---

## Schema Evolution Support

The current architecture supports:
- Adding new tables dynamically
- Adding new fields to existing tables

Not currently supported:
- Removing fields
- Renaming fields
- Changing field types

---

## File Count Summary

- **Total Files:** 25
- **Configuration Files:** 5
- **Django Core Files:** 6
- **API Application Files:** 11
- **Documentation:** 2
- **Ignore Files:** 2

---

*Report generated on: 2026-01-21*
