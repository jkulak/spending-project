"""Tests for database migrations."""

import pytest
from unittest.mock import patch, MagicMock
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from src.database.migrations import check_connection, initialize_database
from src.database.base import Base


class TestDatabaseMigrations:
    """Test database migration functions."""

    def test_check_connection_success(self):
        """Test successful database connection check."""
        mock_engine = MagicMock()
        mock_connection = MagicMock()
        mock_result = MagicMock()
        
        mock_engine.connect.return_value.__enter__.return_value = mock_connection
        mock_connection.execute.return_value = mock_result
        
        with patch('src.database.migrations.db.get_engine', return_value=mock_engine):
            with patch('src.database.migrations.text') as mock_text:
                mock_text.return_value = "SELECT 1"
                result = check_connection()
                
                mock_connection.execute.assert_called_once_with("SELECT 1")
                mock_result.fetchone.assert_called_once()
                assert result is True

    def test_check_connection_failure(self):
        """Test database connection check failure."""
        mock_engine = MagicMock()
        mock_engine.connect.side_effect = Exception("Connection failed")
        
        with patch('src.database.migrations.db.get_engine', return_value=mock_engine):
            result = check_connection()
            
            assert result is False

    def test_initialize_database_success(self):
        """Test successful database initialization."""
        mock_engine = MagicMock()
        
        with patch('src.database.migrations.check_connection', return_value=True):
            with patch('src.database.migrations.db.get_engine', return_value=mock_engine):
                with patch('src.database.migrations.Base.metadata.create_all') as mock_create:
                    result = initialize_database()
                    
                    mock_create.assert_called_once_with(bind=mock_engine)
                    assert result is True

    def test_initialize_database_connection_failure(self):
        """Test database initialization with connection failure."""
        with patch('src.database.migrations.check_connection', return_value=False):
            with patch('src.database.migrations.db.get_engine') as mock_get_engine:
                result = initialize_database()
                
                mock_get_engine.assert_not_called()
                assert result is False

    def test_initialize_database_creation_failure(self):
        """Test database initialization with table creation failure."""
        mock_engine = MagicMock()
        
        with patch('src.database.migrations.check_connection', return_value=True):
            with patch('src.database.migrations.db.get_engine', return_value=mock_engine):
                with patch('src.database.migrations.Base.metadata.create_all', side_effect=Exception("Creation failed")):
                    result = initialize_database()
                    
                    assert result is False


class TestDatabaseMigrationsIntegration:
    """Integration tests for database migrations using real database."""

    @pytest.fixture
    def temp_engine(self):
        """Create temporary in-memory SQLite engine."""
        engine = create_engine("sqlite:///:memory:")
        return engine

    def test_check_connection_integration(self, temp_engine):
        """Integration test for connection check."""
        with patch('src.database.migrations.db.get_engine', return_value=temp_engine):
            result = check_connection()
            assert result is True

    def test_initialize_database_integration(self, temp_engine):
        """Integration test for database initialization."""
        with patch('src.database.migrations.db.get_engine', return_value=temp_engine):
            result = initialize_database()
            assert result is True
            
            # Verify tables were created
            from src.database.models import Spending, Category
            assert temp_engine.dialect.has_table(temp_engine.connect(), Spending.__tablename__)
            assert temp_engine.dialect.has_table(temp_engine.connect(), Category.__tablename__)