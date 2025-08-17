"""Tests for database models."""

import pytest
from datetime import datetime, date, UTC
from decimal import Decimal
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.database.base import Base
from src.database.models import Spending, Category


class TestDatabaseModels:
    """Test database models."""

    @pytest.fixture
    def engine(self):
        """Create in-memory SQLite engine for testing."""
        engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(engine)
        return engine

    @pytest.fixture
    def session(self, engine):
        """Create database session for testing."""
        Session = sessionmaker(bind=engine)
        session = Session()
        yield session
        session.close()

    def test_spending_model_creation(self, session):
        """Test creating a spending model."""
        spending = Spending(
            amount=Decimal("4.50"),
            category="Food",
            datetime=datetime(2024, 1, 15, 10, 30, 0, tzinfo=UTC),
            notes="Morning coffee"
        )
        
        session.add(spending)
        session.commit()
        
        # Verify the spending was created
        retrieved_spending = session.query(Spending).first()
        assert retrieved_spending.amount == Decimal("4.50")
        assert retrieved_spending.category == "Food"
        assert retrieved_spending.notes == "Morning coffee"
        assert retrieved_spending.id is not None
        assert retrieved_spending.created_at is not None
        assert retrieved_spending.updated_at is not None

    def test_spending_model_required_fields(self, session):
        """Test spending model with only required fields."""
        spending = Spending(
            amount=Decimal("45.00")
        )
        
        session.add(spending)
        session.commit()
        
        retrieved_spending = session.query(Spending).first()
        assert retrieved_spending.amount == Decimal("45.00")
        assert retrieved_spending.category is None
        assert retrieved_spending.notes is None
        assert retrieved_spending.datetime is not None  # Should have default

    def test_spending_model_to_dict(self):
        """Test spending model to_dict method."""
        spending = Spending(
            amount=Decimal("12.99"),
            category="Food",
            datetime=datetime(2024, 1, 15, 19, 30, 0, tzinfo=UTC),
            notes="Nice restaurant"
        )
        
        spending_dict = spending.to_dict()
        
        assert spending_dict['category'] == "Food"
        assert spending_dict['amount'] == Decimal("12.99")
        assert spending_dict['category'] == "Food"
        assert spending_dict['notes'] == "Nice restaurant"

    def test_spending_model_repr(self):
        """Test spending model string representation."""
        spending = Spending(
            id=1,
            amount=Decimal("10.00"),
            category="Test Category"
        )
        
        repr_str = repr(spending)
        assert "Spending" in repr_str
        assert "id=1" in repr_str
        assert "category='Test Category'" in repr_str
        assert "amount=10.00" in repr_str

    def test_category_model_creation(self, session):
        """Test creating a category model."""
        category = Category(
            name="Transportation",
            description="Expenses related to transportation",
            color="#FF5722"
        )
        
        session.add(category)
        session.commit()
        
        retrieved_category = session.query(Category).first()
        assert retrieved_category.name == "Transportation"
        assert retrieved_category.description == "Expenses related to transportation"
        assert retrieved_category.color == "#FF5722"
        assert retrieved_category.id is not None
        assert retrieved_category.created_at is not None
        assert retrieved_category.updated_at is not None

    def test_category_model_required_fields(self, session):
        """Test category model with only required fields."""
        category = Category(name="Food")
        
        session.add(category)
        session.commit()
        
        retrieved_category = session.query(Category).first()
        assert retrieved_category.name == "Food"
        assert retrieved_category.description is None
        assert retrieved_category.color is None

    def test_category_model_unique_name(self, session):
        """Test category model name uniqueness constraint."""
        category1 = Category(name="Food")
        category2 = Category(name="Food")
        
        session.add(category1)
        session.commit()
        
        session.add(category2)
        with pytest.raises(Exception):  # Should raise integrity error
            session.commit()

    def test_category_model_to_dict(self):
        """Test category model to_dict method."""
        category = Category(
            name="Entertainment",
            description="Fun activities",
            color="#9C27B0"
        )
        
        category_dict = category.to_dict()
        
        assert category_dict['name'] == "Entertainment"
        assert category_dict['description'] == "Fun activities"
        assert category_dict['color'] == "#9C27B0"

    def test_category_model_repr(self):
        """Test category model string representation."""
        category = Category(id=1, name="Food")
        
        repr_str = repr(category)
        assert "Category" in repr_str
        assert "id=1" in repr_str
        assert "name='Food'" in repr_str

    def test_base_model_timestamps(self, session):
        """Test base model timestamp functionality."""
        category = Category(name="Test")
        session.add(category)
        session.flush()  # Force ID assignment without committing
        
        initial_created_at = category.created_at
        initial_updated_at = category.updated_at
        
        assert initial_created_at is not None
        assert initial_updated_at is not None
        # Check that timestamps are very close (within a reasonable time window)
        time_diff = abs((initial_created_at - initial_updated_at).total_seconds())
        assert time_diff < 1  # Should be within 1 second
        
        # Update the record
        category.name = "Updated Test"
        session.commit()
        
        # Compare timestamps accounting for timezone awareness
        assert category.created_at.replace(tzinfo=None) == initial_created_at.replace(tzinfo=None)
        assert category.updated_at.replace(tzinfo=None) > initial_updated_at.replace(tzinfo=None)

    def test_spending_model_with_currency(self, session):
        """Test spending model with currency field."""
        spending = Spending(
            amount=Decimal("50.00"),
            category="Food",
            currency="USD"
        )
        
        session.add(spending)
        session.commit()
        
        retrieved_spending = session.query(Spending).first()
        assert retrieved_spending.currency == "USD"
        assert retrieved_spending.amount == Decimal("50.00")

    def test_spending_model_currency_default(self, session):
        """Test spending model currency defaults to USD when not specified."""
        spending = Spending(
            amount=Decimal("25.00"),
            category="Transport"
        )
        
        session.add(spending)
        session.commit()
        
        retrieved_spending = session.query(Spending).first()
        assert retrieved_spending.currency == "USD"

    def test_spending_model_currency_validation_valid_codes(self, session):
        """Test spending model accepts valid ISO-4217 currency codes."""
        valid_currencies = ["USD", "EUR", "GBP", "JPY", "CAD", "AUD", "CHF", "CNY"]
        
        for i, currency in enumerate(valid_currencies):
            spending = Spending(
                amount=Decimal(f"{10 + i}.00"),
                category="Test",
                currency=currency
            )
            session.add(spending)
        
        session.commit()
        
        spendings = session.query(Spending).all()
        assert len(spendings) == len(valid_currencies)
        for spending in spendings:
            assert spending.currency in valid_currencies

    def test_spending_model_currency_validation_invalid_codes(self, session):
        """Test spending model rejects invalid currency codes."""
        invalid_currencies = ["XYZ", "ABC", "123", "us"]
        
        for currency in invalid_currencies:
            with pytest.raises(ValueError):  # Should raise validation error at instantiation
                Spending(
                    amount=Decimal("10.00"),
                    category="Test",
                    currency=currency
                )
        
        # Test empty string separately - it should default to USD, not raise error
        spending = Spending(
            amount=Decimal("10.00"),
            category="Test",
            currency=""
        )
        assert spending.currency == "USD"

    def test_spending_model_currency_case_sensitivity(self, session):
        """Test spending model currency field is case sensitive and requires uppercase."""
        with pytest.raises(ValueError, match="Currency code must be uppercase"):
            Spending(
                amount=Decimal("10.00"),
                category="Test",
                currency="usd"  # lowercase should fail
            )

    def test_spending_model_to_dict_includes_currency(self):
        """Test spending model to_dict includes currency field."""
        spending = Spending(
            amount=Decimal("15.99"),
            category="Food",
            currency="EUR",
            notes="European meal"
        )
        
        spending_dict = spending.to_dict()
        
        assert spending_dict['currency'] == "EUR"
        assert spending_dict['amount'] == Decimal("15.99")
        assert spending_dict['category'] == "Food"

    def test_spending_model_repr_includes_currency(self):
        """Test spending model repr includes currency information."""
        spending = Spending(
            id=1,
            amount=Decimal("100.00"),
            category="Shopping",
            currency="GBP"
        )
        
        repr_str = repr(spending)
        assert "Spending" in repr_str
        assert "id=1" in repr_str
        assert "amount=100.00" in repr_str
        assert "GBP" in repr_str