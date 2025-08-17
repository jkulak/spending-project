"""Database migration utilities."""

import structlog
from sqlalchemy import text
from .connection import db
from .base import Base

logger = structlog.get_logger(__name__)


def check_connection():
    """Check database connection."""
    try:
        engine = db.get_engine()
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1"))
            result.fetchone()
        logger.info("Database connection successful")
        return True
    except Exception as e:
        logger.error("Database connection failed", error=str(e))
        return False


def initialize_database():
    """Check database readiness for application startup.
    
    Note: This function only verifies database connectivity.
    For schema management, use Alembic migrations:
    docker exec spendings-dev alembic upgrade head
    """
    if not check_connection():
        return False
    
    try:
        # Only verify that we can connect to the database
        # Schema creation is handled exclusively by Alembic migrations
        engine = db.get_engine()
        with engine.connect() as connection:
            # Check if the database is accessible and ready
            # Use a database-agnostic query
            result = connection.execute(text("SELECT 1 as ready"))
            ready_check = result.fetchone()[0]
            if ready_check == 1:
                logger.info("Database ready for application")
            else:
                logger.warning("Database readiness check returned unexpected result")
                return False
        return True
    except Exception as e:
        logger.error("Database readiness check failed", error=str(e))
        return False