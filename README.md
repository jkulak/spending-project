# Spendings Tracker

A personal expense tracking application with PostgreSQL database, CSV import functionality, and comprehensive logging.

## Project Overview

This application provides:
- **Personal expense tracking** with PostgreSQL database storage
- **CSV import system** for importing expense data from external sources
- **Category management** with automatic category creation
- **Comprehensive logging** using structlog for observability
- **Database migrations** using Alembic
- **Dockerized development environment** with dev containers support

## Quick Start

### Using Dev Containers (Recommended for VSCode)

**Dev Containers provide the fastest and most consistent development experience with zero local setup required.**

1. **Prerequisites**:
   - Install [VSCode](https://code.visualstudio.com/)
   - Install [Dev Containers extension](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers)
   - Install [Docker](https://www.docker.com/get-started)

2. **Open in Dev Container**:
   - Clone and open the project in VSCode
   - VSCode will detect the `.devcontainer/` configuration automatically
   - Click "Reopen in Container" when prompted, or press `Ctrl/Cmd + Shift + P` and run "Dev Containers: Reopen in Container"
   - VSCode will build the development container (first time may take 2-3 minutes)

3. **Development inside the container**:
   ```bash
   # Run the application
   python src/main.py
   
   # Import CSV data (see CSV Import section below)
   python -m cli.import_command expenses.csv
   
   # Run database migrations
   alembic upgrade head
   
   # Run tests with coverage
   pytest -v --cov=src
   
   # Run tests with detailed output
   pytest tests/ -v
   
   # Install new dependencies (updates Pipfile automatically)
   pipenv install <package>
   pipenv install --dev <dev-package>
   ```

**The dev container includes**:
- **Python 3.12** with pipenv and all dependencies pre-installed
- **Automatic VSCode extensions**: Python, Ruff (linting/formatting), Docker, Jupyter, Testing
- **Pre-configured Python interpreter** at `/opt/venv/bin/python`
- **Automatic code formatting** on save with Ruff
- **Test discovery** pre-configured for pytest in `tests/` directory
- **Live file synchronization** - changes in VSCode sync instantly to the container
- **Non-root user** (`appuser`) for security
- **Proper PYTHONPATH** configuration for clean imports

**Key Benefits**:
- ✅ **Zero local Python setup** - everything runs in the container
- ✅ **Consistent environment** - same Python version and dependencies for everyone
- ✅ **Instant productivity** - extensions and settings pre-configured
- ✅ **Isolated development** - no conflicts with local Python installations
- ✅ **Easy dependency management** - pipenv commands work seamlessly

### Using Docker (Alternative)

1. **Run the application**:
   ```bash
   docker compose up
   ```

2. **Run tests**:
   ```bash
   docker compose --profile testing up
   ```

3. **Interactive development**:
   ```bash
   docker compose --profile development up
   ```

### Local Development

1. **Install dependencies**:
   ```bash
   pip install pipenv
   pipenv install --dev
   ```

2. **Activate virtual environment**:
   ```bash
   pipenv shell
   ```

3. **Run the application**:
   ```bash
   python src/main.py
   ```

4. **Run tests**:
   ```bash
   pytest
   ```

## Development Workflow

### Docker Development

The project includes three Docker Compose profiles for different development needs:

#### 1. Running the Application
```bash
docker compose up
```
- Runs the main application
- Mounts current directory for live code changes
- Uses non-root user for security

#### 2. Running Tests
```bash
docker compose --profile testing up
```
- Executes all tests with verbose output
- Mounts current directory to test latest changes
- Automatically exits after test completion

#### 3. Interactive Development

**Option 1 (Detached + Exec)**:
```bash
docker compose --profile development up -d
docker exec -it python-project-dev bash
```

**Option 2 (Direct Run)**:
```bash
docker compose --profile development run --rm dev
```

Both options provide:
- Interactive bash shell inside the container
- Full access to the containerized environment  
- All dependencies pre-installed and ready to use

**Note**: Running `docker compose --profile development up` (without `-d`) only shows container logs and doesn't provide shell access. Use one of the two options above for interactive development.

#### Useful Docker Commands
```bash
# Build the image manually
docker build -t python-project .

# Run a one-off command
docker compose run --rm app python main.py

# Run tests in a one-off container
docker compose run --rm test

# Stop and remove all containers
docker compose down
```

### Local Development (Pipenv)

If you prefer local development without Docker:

```bash
# Install dependencies
pipenv install --dev

# Activate virtual environment
pipenv shell

# Run application
python src/main.py

# Run tests
pytest -v

# Run specific test file
pytest tests/test_main.py

# Install new dependency
pipenv install <package_name>

# Install new dev dependency
pipenv install --dev <package_name>
```

## Testing

The project uses pytest for testing with the following setup:

- **Test directory**: `tests/` - Contains all test files
- **Test files**: `tests/test_main.py` - Tests for main.py functions
- **Configuration**: `pytest.ini` - Configured to run tests from tests/ directory
- **Test runner**: pytest with verbose output and short traceback
- **Import structure**: Uses PYTHONPATH for clean imports from src/ directory

### Running Tests

**With Docker**:
```bash
# Run all tests
docker compose --profile testing up

# Run tests interactively
docker compose run --rm test

# Run tests with custom options
docker compose run --rm app pytest -v -s
```

**Locally**:
```bash
# With pipenv
pipenv run pytest

# In activated virtual environment
pytest

# With specific options
pytest -v --tb=short
```

## CSV Import System

The application includes a powerful CSV import system for importing expense data from external sources like expense tracking apps or bank exports.

### Supported CSV Format

The importer expects CSV files with the following columns:
- **Date&Time**: Transaction date (supports multiple formats)
- **Account**: Account name (e.g., "Checking", "Savings", "Credit Card")
- **Category**: Expense category (e.g., "Food", "Transport", "Entertainment")
- **Payee/Place**: Where the transaction occurred (e.g., "Grocery Store", "Gas Station")
- **Amount**: Transaction amount in Polish złoty format (e.g., "-zł45.67", "zł2500.00")
- **Cleared**: Whether the transaction is cleared ("Yes"/"No", "True"/"False")
- **Note**: Optional transaction notes

### Example CSV File

```csv
Date&Time,Account,Category,Payee/Place,Amount,Cleared,Note
02/16/2021 00:56 PM,Checking,Food,Grocery Store,-zł45.67,Yes,Weekly groceries
02/15/2021 14:30,Savings,Salary,Employer,zł2500.00,Yes,Monthly salary
02/14/2021 09:15,Checking,Transport,Gas Station,-zł125.30,Yes,Fuel for car
02/13/2021,Checking,Entertainment,Cinema,-zł25.00,No,Movie tickets
```

### Using the Import Command

#### Basic Import
```bash
# Import CSV file (inside dev container or Docker)
python -m cli.import_command path/to/expenses.csv

# Using Docker exec
docker exec spendings-dev python -m cli.import_command /app/data/expenses.csv
```

#### Import Options
```bash
# Import with custom progress reporting (every 50 rows)
python -m cli.import_command expenses.csv --progress 50

# Import without auto-creating missing categories
python -m cli.import_command expenses.csv --no-auto-categories

# Dry run (validate without importing)
python -m cli.import_command expenses.csv --dry-run

# Get help
python -m cli.import_command --help
```

### Import Features

- **Automatic category creation**: Missing categories are created automatically
- **Data validation**: Comprehensive validation with detailed error reporting
- **Polish currency support**: Handles "zł" prefix and Polish number formats
- **Multiple date formats**: Supports various date/time formats
- **Progress tracking**: Configurable progress reporting intervals
- **Comprehensive logging**: Structured JSON logging for observability
- **Error recovery**: Continues importing valid records even if some fail
- **Duplicate detection**: Income/expense classification based on amount sign

### File Placement for Docker

When using Docker, you have two options to access CSV files:

**Option 1: Place files in the project directory**
```bash
# Place CSV in project root
cp ~/Downloads/expenses.csv /path/to/spendings/

# Import from inside container
docker exec spendings-dev python -m cli.import_command /app/expenses.csv
```

**Option 2: Mount data directory with docker run**
```bash
# For files in data/ directory, use docker run with volume mount
docker run --rm -v ./data:/app/data -v ./src:/app/src \
  --network spendings_spendings-network \
  -e DATABASE_URL=postgresql://app_user:app_password@spendings-db:5432/spendings \
  -e PYTHONPATH=/app/src -w /app \
  spendings-dev python -m cli.import_command data/your_file.csv --dry-run
```

## Database Management

### Running Migrations

```bash
# Inside dev container or with Docker
alembic upgrade head

# Using Docker exec
docker exec spendings-dev alembic upgrade head

# Check current migration status
docker exec spendings-dev alembic current

# View migration history
docker exec spendings-dev alembic history
```

### Creating New Migrations

```bash
# Auto-generate migration from model changes
docker exec spendings-dev alembic revision --autogenerate -m "Description of changes"

# Create empty migration file
docker exec spendings-dev alembic revision -m "Manual migration"
```

## Project Structure

```
.
├── src/                     # Source code directory
│   ├── cli/                 # Command-line interface
│   │   ├── __init__.py      
│   │   └── import_command.py # CSV import CLI command
│   ├── database/            # Database layer
│   │   ├── models/          # Database models
│   │   │   ├── __init__.py
│   │   │   ├── spending.py  # Spending model
│   │   │   └── category.py  # Category model
│   │   ├── __init__.py
│   │   ├── config.py        # Database configuration
│   │   └── migrations.py    # Database utilities
│   ├── importers/           # CSV import system
│   │   ├── __init__.py
│   │   ├── csv_importer.py  # Main CSV importer
│   │   ├── parsers.py       # Data parsing utilities
│   │   └── validators.py    # Data validation utilities
│   ├── __init__.py
│   └── main.py              # Main application entry point
├── alembic/                 # Database migrations
│   ├── versions/            # Migration files
│   └── env.py               # Alembic environment
├── tests/                   # Test files directory
│   ├── __init__.py
│   └── test_main.py         # Application tests
├── .devcontainer/           # VS Code dev container config
├── alembic.ini              # Alembic configuration
├── requirements.txt         # Python dependencies
├── requirements-dev.txt     # Development dependencies
├── pytest.ini              # Pytest configuration
├── Dockerfile               # Multi-stage Docker build
├── compose.yml              # Docker Compose configuration
├── .dockerignore            # Docker build exclusions
├── CLAUDE.md                # Claude Code guidance
└── README.md                # This file
```

### Directory Structure Benefits

- **`src/`**: Clean separation of source code from configuration files
- **`src/cli/`**: Command-line interface utilities (CSV import, etc.)
- **`src/database/`**: Database layer with models and utilities
- **`src/database/models/`**: Organized database models in separate files
- **`src/importers/`**: CSV import system with parsing and validation
- **`alembic/`**: Database migration management
- **`tests/`**: Dedicated directory for all test files
- **Scalability**: Modular structure ready for additional features
- **Clear separation**: Database, business logic, and CLI concerns separated
- **Docker optimization**: Selective mounting of directories in containers

## Docker Best Practices

This project implements several Docker best practices:

- **Multi-stage builds**: Separate builder and runtime stages for smaller images
- **Security**: Non-root user execution (uid 1000)
- **Layer caching**: Dependencies installed before code copy
- **Minimal base image**: Uses `python:3.12-slim`
- **Health checks**: Container monitoring and status reporting
- **Environment optimization**: Proper Python environment variables

## Requirements

### 🚀 Dev Containers (Recommended - Zero Local Setup)
- **VSCode**: Latest version with Dev Containers extension
- **Docker Desktop**: For running containers
- **That's it!** No local Python, pipenv, or dependencies needed

### Alternative Development Methods
- **Docker & Docker Compose**: For containerized development without VSCode  
- **Python 3.12+**: For local development
- **PostgreSQL**: Database (included in Docker setup)
- **Required Python packages**: See requirements.txt and requirements-dev.txt

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests: `docker compose --profile testing up`
5. Submit a pull request

## License

This project is a development scaffold and template.