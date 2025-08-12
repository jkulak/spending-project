"""Test configuration and fixtures for API tests."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database.base import Base
from database.models.category import Category
from database.models.spending import Spending
from api.main import app, get_db_session


# Test database setup
SQLITE_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLITE_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    """Override database dependency for testing."""
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db_session] = override_get_db


@pytest.fixture(scope="function")
def test_db():
    """Create and clean up test database for each test."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(test_db):
    """Create test client."""
    return TestClient(app)


@pytest.fixture(scope="function")
def db_session(test_db):
    """Create database session for tests."""
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def sample_categories(db_session):
    """Create sample categories for testing."""
    categories = [
        Category(name="Food", description="Food expenses", color="#FF0000"),
        Category(name="Transport", description="Transportation costs", color="#00FF00"),
        Category(name="Entertainment", description="Fun activities", color="#0000FF"),
    ]
    
    for category in categories:
        db_session.add(category)
    db_session.commit()
    
    return categories


@pytest.fixture
def sample_spendings(db_session, sample_categories):
    """Create sample spendings for testing."""
    from datetime import date
    from decimal import Decimal
    
    spendings = [
        Spending(
            description="Grocery shopping",
            amount=Decimal("-45.67"),
            category="Food",
            date=date(2024, 1, 15),
            notes="Weekly groceries",
            account="Checking",
            payee="Grocery Store",
            is_income=False,
            cleared=True
        ),
        Spending(
            description="Bus ticket",
            amount=Decimal("-5.50"),
            category="Transport",
            date=date(2024, 1, 16),
            notes="Daily commute",
            account="Checking",
            payee="Public Transport",
            is_income=False,
            cleared=True
        ),
        Spending(
            description="Salary",
            amount=Decimal("2500.00"),
            category="Salary",
            date=date(2024, 1, 1),
            notes="Monthly salary",
            account="Checking",
            payee="Employer",
            is_income=True,
            cleared=True
        ),
        Spending(
            description="Movie tickets",
            amount=Decimal("-25.00"),
            category="Entertainment",
            date=date(2024, 1, 20),
            notes="Weekend movie",
            account="Checking",
            payee="Cinema",
            is_income=False,
            cleared=True
        ),
    ]
    
    for spending in spendings:
        db_session.add(spending)
    db_session.commit()
    
    return spendings