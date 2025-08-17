# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Main rules for Claude Code
Important: There is only docker intalled locally on this host. Always use Docker to run tests, install dependecies and manage the development environment.
Important: Always follow TDD (Test Driven Development). Before implementing functionality, always write tests.

1. **Understand the Code**: Analyze the code structure, dependencies, and functionality before making changes.
2. **Follow Project Conventions**: Adhere to existing coding styles, naming conventions, and project structure.
3. **Use Existing Tools**: Leverage existing tools for linting, formatting, and testing to maintain code quality.
4. **Document Changes**: Update documentation and comments to reflect any changes made to the codebase.
5. **Seek Feedback**: Encourage code reviews and discussions to improve code quality and share knowledge.
6. **Follow Best Practices**: Adhere to established best practices for coding, testing, and documentation including 12-factor app principles.
7. **Test Driven Development**: Write tests before implementing new features or fixing bugs to ensure code quality and functionality.

## Commands

### Development Environment
The project supports three development environments:

**Dev Container (Recommended)**:
- VS Code automatically detects `.devcontainer/devcontainer.json`
- Pre-configured with Python 3.12, Ruff formatter/linter, and pytest
- Uses `/usr/local/bin/python` as interpreter

**Docker Compose**:
```bash
# Run application
docker compose up

# Run tests  
docker compose --profile testing up

# Interactive development shell
docker compose --profile development up -d
docker exec -it python-project-dev bash
```

**Local Development**:
```bash
pip install -r requirements-dev.txt
```

### Testing
```bash
# In dev container or local environment
pytest -v --cov=src

# Run specific test file
pytest tests/test_main.py -v

# Run API tests specifically
pytest tests/api/ -v

# Run with coverage
pytest tests/ -v --cov=src --cov-report=html

# With Docker (RECOMMENDED - fast execution, exits immediately)
docker compose run --rm test

# Run specific test file with Docker
docker compose run --rm test python -m pytest tests/test_main.py -v

# Run API tests specifically with Docker
docker compose run --rm test python -m pytest tests/api/ -v

# Run with coverage using Docker
docker compose run --rm test python -m pytest tests/ -v --cov=src --cov-report=html

# Alternative: Run with profile (slower, keeps services running)
docker compose --profile testing up

# Stop services when done with alternative method
docker compose --profile testing down
```

### Linting/Formatting
- Ruff is configured in dev container for auto-format on save
- Manual formatting: Use Ruff extension in VS Code or run `ruff format .`
- No separate lint command configured - relies on Ruff extension

### Running the Application
```bash
# In dev container or local
python src/main.py

# With Docker
docker compose up

# Run API server
docker compose up api
```

## Architecture

### Project Structure
```
src/                 # All source code
├── api/             # FastAPI REST API
│   ├── __init__.py
│   └── main.py      # API endpoints and application
├── cli/             # Command-line interface
│   ├── __init__.py
│   └── import_command.py # CSV import CLI command
├── database/        # Database layer
│   ├── models/      # Database models
│   │   ├── __init__.py
│   │   ├── spending.py # Spending model
│   │   └── category.py # Category model
│   ├── __init__.py
│   ├── base.py      # Base model and declarative base
│   ├── config.py    # Database configuration
│   └── connection.py # Database connection management
├── importers/       # CSV import system
│   ├── __init__.py
│   ├── csv_importer.py # Main CSV importer
│   ├── parsers.py   # Data parsing utilities
│   └── validators.py # Data validation utilities
├── __init__.py     
└── main.py          # Entry point with hello() function

tests/               # All test files  
├── api/             # API-specific tests
│   ├── __init__.py
│   ├── conftest.py  # API test fixtures and configuration
│   ├── test_categories.py # Tests for categories endpoints
│   ├── test_spendings.py  # Tests for spendings endpoints
│   └── test_api_general.py # General API tests
├── __init__.py
└── test_main.py     # Tests for main.py
```

### Key Components
- **FastAPI REST API**: Full-featured API with sorting, filtering, pagination, and auto-generated documentation
- **Database Layer**: SQLAlchemy models with PostgreSQL support and connection management
- **CSV Import System**: Robust CSV importer with validation, error handling, and progress tracking
- **CLI Interface**: Command-line tools for data import and management
- **Testing**: Comprehensive pytest suite with API testing using TestClient and database fixtures
- **Docker Multi-stage**: Optimized production builds with non-root user (uid 1000), using system Python without virtual environments

### Import Structure
- Tests use `sys.path` manipulation to import from `src/` directory
- Dev container sets `PYTHONPATH=/app/src` for clean imports
- Production Docker sets proper Python path in health check

### Dependencies
- **Runtime**: FastAPI, SQLAlchemy, PostgreSQL driver, Alembic for migrations, structlog for logging (defined in `requirements.txt`)
- **Development**: pytest, pytest-cov, httpx, pytest-asyncio for testing and coverage (defined in `requirements-dev.txt`)
- **Python Version**: 3.12 (enforced in Dockerfiles)

## Development Notes
- All environments use non-root user (appuser/uid 1000) for security
- API tests use SQLite in-memory database for fast testing
- Docker volumes mount source code read-only in production profile
- Dev container includes Ruff, Copilot, and Python extensions pre-configured
- API endpoints include comprehensive error handling and validation
- Database connections use connection pooling and health checks
