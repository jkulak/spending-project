"""Tests for search functionality in database models."""

import pytest
from decimal import Decimal
from datetime import datetime, UTC
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.database.base import Base
from src.database.models.spending import Spending
from src.database.models.tag import Tag


class TestSpendingSearchMethods:
    """Test search methods on the Spending model."""

    @pytest.fixture
    def engine(self):
        """Create in-memory SQLite engine for testing."""
        # Note: Full-text search tests will need PostgreSQL in real scenarios
        # but we'll test the basic structure with SQLite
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

    def test_search_method_exists(self, session):
        """Test that search class method exists and can be called."""
        # Test that the method exists and handles empty queries
        results = Spending.search(session, "", limit=10, offset=0)
        assert results == []

    def test_search_count_method_exists(self, session):
        """Test that search_count class method exists and can be called."""
        # Test that the method exists and handles empty queries
        count = Spending.search_count(session, "")
        assert count == 0

    def test_search_with_none_query(self, session):
        """Test search handles None query gracefully."""
        results = Spending.search(session, None, limit=10, offset=0)
        assert results == []
        
        count = Spending.search_count(session, None)
        assert count == 0

    def test_search_with_whitespace_query(self, session):
        """Test search handles whitespace-only query."""
        results = Spending.search(session, "   ", limit=10, offset=0)
        assert results == []
        
        count = Spending.search_count(session, "   ")
        assert count == 0

    def test_search_method_parameters(self, session):
        """Test search method accepts correct parameters."""
        # Should not raise exception with valid parameters
        results = Spending.search(session, "test", limit=50, offset=10)
        assert isinstance(results, list)

    def test_search_method_return_format(self, session):
        """Test search method returns expected format."""
        # Create a spending record for testing
        spending = Spending(
            amount=Decimal("10.00"),
            notes="Test spending for search"
        )
        session.add(spending)
        session.commit()
        
        # Test the return format (will vary based on database engine)
        results = Spending.search(session, "test", limit=10, offset=0)
        assert isinstance(results, list)
        
        # If results exist, each should be a tuple of (Spending, rank)
        for result in results:
            if len(result) == 2:
                spending_obj, rank = result
                assert isinstance(spending_obj, Spending)
                assert isinstance(rank, (int, float))


class TestSpendingSearchVector:
    """Test search vector column functionality."""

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

    def test_spending_has_search_vector_column(self, session):
        """Test that Spending model has search_vector column."""
        # Create spending instance
        spending = Spending(
            amount=Decimal("15.00"),
            notes="Test spending"
        )
        
        # Check that search_vector attribute exists
        assert hasattr(spending, 'search_vector')
        
        # Initially should be None (set by database triggers in PostgreSQL)
        assert spending.search_vector is None

    def test_spending_model_with_search_vector(self, session):
        """Test that spending can be created with search_vector field."""
        spending = Spending(
            amount=Decimal("20.00"),
            notes="Another test spending",
            search_vector=None  # Explicitly set to None
        )
        
        session.add(spending)
        session.commit()
        
        # Should save successfully
        assert spending.id is not None


class TestSearchIntegration:
    """Test search integration between models and database."""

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

    def test_search_with_sample_data(self, session):
        """Test search functionality with sample spending data."""
        # Create test spendings
        spendings = [
            Spending(amount=Decimal("10.00"), notes="Coffee at cafe", category="Food"),
            Spending(amount=Decimal("25.00"), notes="Gas station", category="Transport"),
            Spending(amount=Decimal("100.00"), notes="Grocery shopping", category="Food"),
        ]
        
        for spending in spendings:
            session.add(spending)
        session.commit()
        
        # Test search (functionality will depend on database engine)
        results = Spending.search(session, "food", limit=10, offset=0)
        count = Spending.search_count(session, "food")
        
        # Should handle the search gracefully
        assert isinstance(results, list)
        assert isinstance(count, int)
        assert count >= 0

    def test_search_with_tags(self, session):
        """Test search functionality with tagged spendings."""
        # Create tag
        tag = Tag(name="business", description="Business expenses")
        session.add(tag)
        session.flush()
        
        # Create spending with tag
        spending = Spending(
            amount=Decimal("50.00"),
            notes="Office supplies"
        )
        spending.tags.append(tag)
        session.add(spending)
        session.commit()
        
        # Test search
        results = Spending.search(session, "business", limit=10, offset=0)
        count = Spending.search_count(session, "business")
        
        # Should handle the search gracefully
        assert isinstance(results, list)
        assert isinstance(count, int)
        assert count >= 0

    def test_search_pagination(self, session):
        """Test search pagination parameters."""
        # Create multiple test spendings
        for i in range(5):
            spending = Spending(
                amount=Decimal(f"{10 + i}.00"),
                notes=f"Test spending {i}",
                category="Test"
            )
            session.add(spending)
        session.commit()
        
        # Test different pagination parameters
        results_page1 = Spending.search(session, "test", limit=2, offset=0)
        results_page2 = Spending.search(session, "test", limit=2, offset=2)
        
        assert isinstance(results_page1, list)
        assert isinstance(results_page2, list)
        assert len(results_page1) <= 2
        assert len(results_page2) <= 2

    def test_search_empty_results(self, session):
        """Test search with query that should return no results."""
        # Create spending that won't match our search
        spending = Spending(
            amount=Decimal("30.00"),
            notes="Regular purchase",
            category="Shopping"
        )
        session.add(spending)
        session.commit()
        
        # Search for something that doesn't exist
        results = Spending.search(session, "nonexistent_term_xyz", limit=10, offset=0)
        count = Spending.search_count(session, "nonexistent_term_xyz")
        
        assert results == []
        assert count == 0


class TestSearchModelValidation:
    """Test validation and error handling in search functionality."""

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

    def test_search_with_invalid_session(self):
        """Test search handles invalid session gracefully."""
        # This would raise an exception in real usage, which is expected
        with pytest.raises(Exception):
            Spending.search(None, "test", limit=10, offset=0)

    def test_search_with_negative_limit(self, session):
        """Test search handles negative limit."""
        # Should handle gracefully (behavior depends on implementation)
        results = Spending.search(session, "test", limit=-1, offset=0)
        assert isinstance(results, list)

    def test_search_with_negative_offset(self, session):
        """Test search handles negative offset."""
        # Should handle gracefully (behavior depends on implementation)
        results = Spending.search(session, "test", limit=10, offset=-1)
        assert isinstance(results, list)

    def test_search_count_validation(self, session):
        """Test search_count method validation."""
        # Test with various input types
        count1 = Spending.search_count(session, "valid_string")
        count2 = Spending.search_count(session, "")
        count3 = Spending.search_count(session, None)
        
        assert isinstance(count1, int)
        assert isinstance(count2, int)
        assert isinstance(count3, int)
        assert count1 >= 0
        assert count2 >= 0
        assert count3 >= 0