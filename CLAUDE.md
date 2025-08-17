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
# Start application + database
docker compose up

# API server only
docker compose up api

# Interactive development shell
docker compose run --rm dev

# Check application health
curl http://localhost:8000/health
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

tests/                   # Comprehensive test suite (154 tests)
├── api/                # API endpoint tests
├── test_*.py           # Unit tests
└── conftest.py         # Test configuration
```

## Key Technical Details

### Database
- **PostgreSQL** with SQLAlchemy ORM
- Models: Spending (with currency validation), Category, Tag
- Connection pooling and health checks
- Migrations handled via initialization

### API
- **FastAPI** with auto-generated docs at `/docs`
- Paginated responses with `data` and `pagination` fields
- Comprehensive filtering, sorting, and validation
- CORS enabled for frontend integration

### Testing
- **154 tests** covering API, database, importers, and core logic
- SQLite in-memory for fast test execution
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
- `GET /spendings` - List spendings (paginated, filterable)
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