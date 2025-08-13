"""Tests for database connection."""

import pytest
from unittest.mock import patch, MagicMock
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from src.database.connection import DatabaseConnection


class TestDatabaseConnection:
    """Test database connection."""

    def test_database_connection_init_with_custom_url(self):
        """Test database connection initialization with custom URL."""
        custom_url = "sqlite:///./tests/test.db"
        db_conn = DatabaseConnection(custom_url)
        assert db_conn.database_url == custom_url

    def test_database_connection_init_with_default_url(self):
        """Test database connection initialization with default URL."""
        with patch('src.database.connection.config') as mock_config:
            mock_config.url = 'postgresql://default:default@default:5432/default'
            db_conn = DatabaseConnection()
            assert db_conn.database_url == 'postgresql://default:default@default:5432/default'

    def test_get_engine_creates_postgresql_engine(self):
        """Test get_engine creates PostgreSQL engine with correct configuration."""
        db_conn = DatabaseConnection("postgresql://test:test@test:5432/test")
        
        with patch('src.database.connection.create_engine') as mock_create_engine:
            mock_engine = MagicMock()
            mock_create_engine.return_value = mock_engine
            
            engine = db_conn.get_engine()
            
            mock_create_engine.assert_called_once_with(
                "postgresql://test:test@test:5432/test",
                pool_pre_ping=True,
                pool_recycle=300,
            )
            assert engine == mock_engine

    def test_get_engine_creates_sqlite_engine(self):
        """Test get_engine creates SQLite engine with correct configuration."""
        db_conn = DatabaseConnection("sqlite:///./tests/test.db")
        
        with patch('src.database.connection.create_engine') as mock_create_engine:
            with patch('src.database.connection.StaticPool') as mock_static_pool:
                mock_engine = MagicMock()
                mock_create_engine.return_value = mock_engine
                
                engine = db_conn.get_engine()
                
                mock_create_engine.assert_called_once_with(
                    "sqlite:///./tests/test.db",
                    connect_args={"check_same_thread": False},
                    poolclass=mock_static_pool,
                )
                assert engine == mock_engine

    def test_get_engine_caches_engine(self):
        """Test get_engine caches the engine instance."""
        db_conn = DatabaseConnection("sqlite:///./tests/test.db")
        
        with patch('src.database.connection.create_engine') as mock_create_engine:
            mock_engine = MagicMock()
            mock_create_engine.return_value = mock_engine
            
            engine1 = db_conn.get_engine()
            engine2 = db_conn.get_engine()
            
            mock_create_engine.assert_called_once()
            assert engine1 == engine2 == mock_engine

    def test_get_session_factory(self):
        """Test get_session_factory creates sessionmaker."""
        db_conn = DatabaseConnection("sqlite:///./tests/test.db")
        
        with patch('src.database.connection.sessionmaker') as mock_sessionmaker:
            with patch.object(db_conn, 'get_engine') as mock_get_engine:
                mock_engine = MagicMock()
                mock_get_engine.return_value = mock_engine
                mock_factory = MagicMock()
                mock_sessionmaker.return_value = mock_factory
                
                factory = db_conn.get_session_factory()
                
                mock_sessionmaker.assert_called_once_with(
                    bind=mock_engine,
                    autocommit=False,
                    autoflush=False,
                )
                assert factory == mock_factory

    def test_get_session_context_manager(self):
        """Test get_session context manager."""
        db_conn = DatabaseConnection("sqlite:///./tests/test.db")
        
        mock_session = MagicMock()
        mock_factory = MagicMock(return_value=mock_session)
        
        with patch.object(db_conn, 'get_session_factory', return_value=mock_factory):
            with db_conn.get_session() as session:
                assert session == mock_session
                # Simulate some database operation
                session.query.return_value = "result"
            
            mock_session.commit.assert_called_once()
            mock_session.close.assert_called_once()

    def test_get_session_context_manager_rollback_on_exception(self):
        """Test get_session context manager rolls back on exception."""
        db_conn = DatabaseConnection("sqlite:///./tests/test.db")
        
        mock_session = MagicMock()
        mock_factory = MagicMock(return_value=mock_session)
        
        with patch.object(db_conn, 'get_session_factory', return_value=mock_factory):
            with pytest.raises(Exception, match="Test error"):
                with db_conn.get_session() as session:
                    assert session == mock_session
                    raise Exception("Test error")
            
            mock_session.rollback.assert_called_once()
            mock_session.close.assert_called_once()
            mock_session.commit.assert_not_called()

    def test_close_disposes_engine(self):
        """Test close method disposes engine."""
        db_conn = DatabaseConnection("sqlite:///./tests/test.db")
        
        mock_engine = MagicMock()
        # Set the engine directly to mock it
        db_conn._engine = mock_engine
        
        # Close connection
        db_conn.close()
        
        mock_engine.dispose.assert_called_once()
        assert db_conn._engine is None
        assert db_conn._session_factory is None