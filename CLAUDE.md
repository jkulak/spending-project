# CLAUDE.md

This file provides guidance to Claude Code when working with this spendings tracker backend.

## Core Rules
- **Docker Only**: Use Docker for all operations (tests, development, dependencies)
- **TDD First**: Write tests before implementing features
- **FastAPI + SQLAlchemy + PostgreSQL** stack

## Essential Commands

### Testing (Primary Workflow)
```bash
# Run all tests (FAST - recommended)
docker compose run --rm test

# Specific test file
docker compose run --rm test python -m pytest tests/test_main.py -v

# API tests only
docker compose run --rm test python -m pytest tests/api/ -v

# With coverage
docker compose run --rm test python -m pytest tests/ -v --cov=src --cov-report=html
```

### Development
```bash
# Start database only (for fresh environment)
docker compose up db -d

# Run database migrations (REQUIRED for new environments)
docker compose run --rm dev alembic upgrade head

# Start application + database
docker compose up

# API server only
docker compose up api

# Interactive development shell
docker compose run --rm dev

# Check application health
curl http://localhost:8000/health
```

### Database Migrations
```bash
# Check migration status
docker compose run --rm dev alembic current

# Run migrations (unified schema)
docker compose run --rm dev alembic upgrade head

# Note: The project uses a unified migration file containing the complete schema
# All tables, functions, triggers, and indexes are in one migration: unified_schema_2025

# Create new migration (after model changes)
docker compose run --rm dev alembic revision --autogenerate -m "Description of changes"

# Downgrade migration (if needed)
docker compose run --rm dev alembic downgrade -1
```

## Project Structure
```
src/
├── api/main.py          # FastAPI app with REST endpoints
├── database/
│   ├── models/          # SQLAlchemy models (Spending, Category, Tag)
│   ├── connection.py    # DB connection management
│   └── migrations.py    # DB initialization
├── importers/           # CSV import system
├── cli/                 # Command-line tools
└── main.py             # Application entry point

tests/                   # Comprehensive test suite (188 tests)
├── api/                # API endpoint tests
├── test_*.py           # Unit tests
└── conftest.py         # Test configuration
```

## Key Technical Details

### Database
- **PostgreSQL** with SQLAlchemy ORM
- Models: Spending (with currency validation), Category, Tag
- **Full-text search** with PostgreSQL tsvector and GIN indexes
- Automatic search vector maintenance via database triggers
- Connection pooling and health checks
- **Unified migration** containing complete schema in single file

### API
- **FastAPI** with auto-generated docs at `/docs`
- Paginated responses with `data` and `pagination` fields
- **Full-text search** endpoint: `/spendings/search?q=query`
- Search across all fields: notes, category, payee, account, amount, datetime, tags
- Comprehensive filtering, sorting, and validation
- CORS enabled for frontend integration

### Testing
- **188 tests** covering API, database, importers, search, and core logic
- SQLite in-memory for fast test execution (with PostgreSQL compatibility)
- TestClient for API testing
- Comprehensive fixtures and mocking

### Development Environment
- **Python 3.12** in all environments
- **Ruff** for formatting/linting (auto-configured in VS Code)
- **Non-root user** (uid 1000) for security
- Environment variables in compose files

## Quick Reference

### Important Endpoints
- `GET /health` - Health check
- `GET /categories` - List categories (paginated)
- `GET /spendings` - List spendings (paginated, filterable, searchable)
- `GET /spendings/search` - Full-text search across all spending fields
- `GET /docs` - API documentation

### File Extensions & Types
- `.py` - Python source code
- `pytest.ini` - Test configuration
- `compose.yml` - Docker services configuration
- `requirements*.txt` - Python dependencies

### Environment Variables
- `DATABASE_URL` - PostgreSQL connection string
- `PYTHONPATH=/app/src` - Python import path
- `PYTHONDONTWRITEBYTECODE=1` - Performance optimization

## Common Patterns
- All API responses use paginated format: `{data: [...], pagination: {...}}`
- Currency codes must be uppercase 3-letter ISO-4217 (e.g., "USD")
- Tests expect specific response structures - update tests when changing API
- Use `docker compose run --rm` for one-time operations
- Use `docker compose up` for persistent services

## Search Functionality
- **Full-text search** across notes, categories, payee, account, tags, amount, and dates
- **Dedicated endpoint**: `GET /spendings/search?q=coffee`
- **Integrated search**: `GET /spendings?search=coffee&category=Food`
- **PostgreSQL powered** - uses tsvector and GIN indexes for performance
- **Automatic ranking** - results ordered by relevance
- **Search supports**:
  - Multiple words: `q=grocery store`
  - Case insensitive: `coffee` = `COFFEE`
  - Combined with filters: `search=coffee&date_from=2024-01-01`
- **Database triggers** automatically maintain search vectors
- **Migration required**: `docker compose run --rm dev alembic upgrade head`

## Migration Best Practices
- **Never run app before migrations** in fresh environments
- **Application does NOT create tables** - only Alembic migrations do
- **Always run migrations first**: `alembic upgrade head`
- **Check migration status**: `alembic current` before starting work
- **Auto-generate migrations**: `alembic revision --autogenerate` after model changes