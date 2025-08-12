"""Database configuration module."""

import os

from dotenv import load_dotenv

load_dotenv()


class DatabaseConfig:
    """Database configuration class."""

    def __init__(self):
        self.database_url = self._get_database_url()

    def _get_database_url(self) -> str:
        """Get database URL from environment variables."""
        database_url = os.getenv("DATABASE_URL")
        if not database_url:
            # Fallback to individual components
            host = os.getenv("DB_HOST", "localhost")
            port = os.getenv("DB_PORT", "5432")
            database = os.getenv("DB_NAME", "spendings")
            username = os.getenv("DB_USER", "app_user")
            password = os.getenv("DB_PASSWORD", "app_password")

            database_url = (
                f"postgresql://{username}:{password}@{host}:{port}/{database}"
            )

        return database_url

    @property
    def url(self) -> str:
        """Get the database URL."""
        return self.database_url


# Global configuration instance
config = DatabaseConfig()
