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
    """Initialize database with basic tables for application startup.
    
    Note: For full migration management, use Alembic commands directly:
    docker exec spendings-dev alembic upgrade head
    """
    if not check_connection():
        return False
    
    try:
        # Create tables using SQLAlchemy metadata for basic initialization
        # This is only for application startup - use Alembic for migrations
        engine = db.get_engine()
        Base.metadata.create_all(bind=engine)
        logger.info("Database initialized successfully")
        return True
    except Exception as e:
        logger.error("Failed to initialize database", error=str(e))
        return False