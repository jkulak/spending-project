"""Database connection management."""

from contextlib import contextmanager
from typing import Generator
from sqlalchemy import create_engine, Engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

from .config import config


class DatabaseConnection:
    """Database connection manager."""
    
    def __init__(self, database_url: str = None):
        """Initialize database connection.
        
        Args:
            database_url: Optional database URL override
        """
        self.database_url = database_url or config.url
        self._engine: Engine = None
        self._session_factory = None
    
    def get_engine(self) -> Engine:
        """Get or create database engine."""
        if self._engine is None:
            connect_args = {}
            
            # For testing with SQLite
            if self.database_url.startswith('sqlite'):
                connect_args = {
                    "check_same_thread": False,
                }
                self._engine = create_engine(
                    self.database_url,
                    connect_args=connect_args,
                    poolclass=StaticPool,
                )
            else:
                self._engine = create_engine(
                    self.database_url,
                    pool_pre_ping=True,
                    pool_recycle=300,
                )
        
        return self._engine
    
    def get_session_factory(self):
        """Get or create session factory."""
        if self._session_factory is None:
            self._session_factory = sessionmaker(
                bind=self.get_engine(),
                autocommit=False,
                autoflush=False,
            )
        return self._session_factory
    
    @contextmanager
    def get_session(self) -> Generator[Session, None, None]:
        """Get database session context manager."""
        session_factory = self.get_session_factory()
        session = session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
    
    def close(self):
        """Close database connections."""
        if self._engine:
            self._engine.dispose()
            self._engine = None
            self._session_factory = None


# Global connection instance
db = DatabaseConnection()