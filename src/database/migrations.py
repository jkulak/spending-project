"""Database migration utilities."""

import structlog
from sqlalchemy import text
from .connection import db
from .base import Base

logger = structlog.get_logger(__name__)


def create_tables():
    """Create all database tables."""
    try:
        engine = db.get_engine()
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully")
        return True
    except Exception as e:
        logger.error("Failed to create database tables", error=str(e))
        return False


def drop_tables():
    """Drop all database tables."""
    try:
        engine = db.get_engine()
        Base.metadata.drop_all(bind=engine)
        logger.info("Database tables dropped successfully")
        return True
    except Exception as e:
        logger.error("Failed to drop database tables", error=str(e))
        return False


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
    """Initialize database with tables and basic data."""
    if not check_connection():
        return False
    
    if not create_tables():
        return False
    
    logger.info("Database initialized successfully")
    return True