"""Tests for database configuration."""

import pytest
from unittest.mock import patch, MagicMock
from src.database.config import DatabaseConfig


class TestDatabaseConfig:
    """Test database configuration."""

    def test_database_config_with_database_url(self):
        """Test database config uses DATABASE_URL when available."""
        with patch.dict('os.environ', {'DATABASE_URL': 'postgresql://test:test@test:5432/test'}):
            config = DatabaseConfig()
            assert config.url == 'postgresql://test:test@test:5432/test'

    def test_database_config_with_individual_components(self):
        """Test database config builds URL from individual components."""
        env_vars = {
            'DB_HOST': 'testhost',
            'DB_PORT': '5433',
            'DB_NAME': 'testdb',
            'DB_USER': 'testuser',
            'DB_PASSWORD': 'testpass'
        }
        
        with patch.dict('os.environ', env_vars, clear=True):
            with patch('src.database.config.load_dotenv'):
                config = DatabaseConfig()
                expected_url = 'postgresql://testuser:testpass@testhost:5433/testdb'
                assert config.url == expected_url

    def test_database_config_with_defaults(self):
        """Test database config uses defaults when environment variables are not set."""
        with patch.dict('os.environ', {}, clear=True):
            with patch('src.database.config.load_dotenv'):
                config = DatabaseConfig()
                expected_url = 'postgresql://app_user:app_password@localhost:5432/spendings'
                assert config.url == expected_url

    def test_database_config_prioritizes_database_url(self):
        """Test that DATABASE_URL takes priority over individual components."""
        env_vars = {
            'DATABASE_URL': 'postgresql://url:url@url:5432/url',
            'DB_HOST': 'component',
            'DB_USER': 'component'
        }
        
        with patch.dict('os.environ', env_vars):
            config = DatabaseConfig()
            assert config.url == 'postgresql://url:url@url:5432/url'