"""Tests for search functionality in the API."""

import pytest
from decimal import Decimal
from datetime import datetime, UTC


class TestSearchEndpoint:
    """Test the dedicated search endpoint."""

    def test_search_endpoint_basic(self, client, sample_spendings):
        """Test basic search functionality."""
        response = client.get("/spendings/search?q=grocery")
        assert response.status_code == 200
        
        data = response.json()
        assert "data" in data
        assert "pagination" in data
        assert "search_info" in data
        
        search_info = data["search_info"]
        assert search_info["query"] == "grocery"
        assert search_info["has_results"] in [True, False]
        assert isinstance(search_info["total_matches"], int)

    def test_search_endpoint_empty_query(self, client, sample_spendings):
        """Test search with empty query returns validation error."""
        response = client.get("/spendings/search?q=")
        assert response.status_code == 400
        assert "empty" in response.json()["detail"].lower()

    def test_search_endpoint_missing_query(self, client, sample_spendings):
        """Test search without query parameter returns validation error."""
        response = client.get("/spendings/search")
        assert response.status_code == 422  # FastAPI validation error

    def test_search_endpoint_with_pagination(self, client, sample_spendings):
        """Test search with pagination parameters."""
        response = client.get("/spendings/search?q=checking&limit=2&offset=0")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["data"]) <= 2
        assert data["pagination"]["limit"] == 2
        assert data["pagination"]["offset"] == 0

    def test_search_endpoint_ranking(self, client, sample_spendings):
        """Test search results include ranking scores."""
        response = client.get("/spendings/search?q=food")
        assert response.status_code == 200
        
        data = response.json()
        if data["data"]:  # If there are results
            for spending in data["data"]:
                assert "search_rank" in spending
                assert isinstance(spending["search_rank"], (int, float))
                assert spending["search_rank"] >= 0

    def test_search_endpoint_no_results(self, client, sample_spendings):
        """Test search with query that returns no results."""
        response = client.get("/spendings/search?q=nonexistent_term_xyz")
        assert response.status_code == 200
        
        data = response.json()
        assert data["data"] == []
        assert data["search_info"]["total_matches"] == 0
        assert data["search_info"]["has_results"] is False


class TestSearchInSpendingsEndpoint:
    """Test search functionality in the main spendings endpoint."""

    def test_spendings_without_search_unchanged(self, client, sample_spendings):
        """Test that regular spendings endpoint behavior is unchanged."""
        response = client.get("/spendings")
        assert response.status_code == 200
        
        data = response.json()
        assert "data" in data
        assert "pagination" in data
        # Should NOT include search_info when no search is performed
        assert "search_info" not in data


class TestSearchContent:
    """Test search across different content types."""

    def test_search_by_notes(self, client, db_session):
        """Test searching in the notes field."""
        from database.models.spending import Spending
        
        # Create spending with specific notes
        spending = Spending(
            amount=Decimal("10.00"),
            notes="Coffee at the local cafe"
        )
        db_session.add(spending)
        db_session.commit()
        
        response = client.get("/spendings/search?q=coffee")
        assert response.status_code == 200
        
        data = response.json()
        # Should find the spending with coffee in notes
        coffee_results = [s for s in data["data"] if "coffee" in s.get("notes", "").lower()]
        assert len(coffee_results) > 0

    def test_search_by_category(self, client, db_session):
        """Test searching in the category field."""
        from database.models.spending import Spending
        
        spending = Spending(
            amount=Decimal("25.00"),
            category="Transportation"
        )
        db_session.add(spending)
        db_session.commit()
        
        response = client.get("/spendings/search?q=transportation")
        assert response.status_code == 200
        
        data = response.json()
        transport_results = [s for s in data["data"] if s.get("category") == "Transportation"]
        assert len(transport_results) > 0

    def test_search_by_payee(self, client, db_session):
        """Test searching in the payee field."""
        from database.models.spending import Spending
        
        spending = Spending(
            amount=Decimal("15.50"),
            payee="Starbucks Coffee"
        )
        db_session.add(spending)
        db_session.commit()
        
        response = client.get("/spendings/search?q=starbucks")
        assert response.status_code == 200
        
        data = response.json()
        starbucks_results = [s for s in data["data"] if "starbucks" in s.get("payee", "").lower()]
        assert len(starbucks_results) > 0

    def test_search_by_account(self, client, db_session):
        """Test searching in the account field."""
        from database.models.spending import Spending
        
        spending = Spending(
            amount=Decimal("100.00"),
            account="Savings Account"
        )
        db_session.add(spending)
        db_session.commit()
        
        response = client.get("/spendings/search?q=savings")
        assert response.status_code == 200
        
        data = response.json()
        savings_results = [s for s in data["data"] if "savings" in s.get("account", "").lower()]
        assert len(savings_results) > 0

    def test_search_by_amount(self, client, db_session):
        """Test searching by amount (converted to text)."""
        from database.models.spending import Spending
        
        spending = Spending(
            amount=Decimal("123.45"),
            notes="Unique amount test"
        )
        db_session.add(spending)
        db_session.commit()
        
        response = client.get("/spendings/search?q=123.45")
        assert response.status_code == 200
        
        data = response.json()
        # Should find spending with amount 123.45
        amount_results = [s for s in data["data"] if str(s.get("amount")) == "123.45"]
        assert len(amount_results) > 0


class TestSearchQueryFormats:
    """Test different search query formats."""

    def test_search_multiple_words(self, client, sample_spendings):
        """Test search with multiple words."""
        response = client.get("/spendings/search?q=grocery store")
        assert response.status_code == 200
        
        data = response.json()
        assert "data" in data
        # PostgreSQL full-text search should handle multiple words

    def test_search_case_insensitive(self, client, sample_spendings):
        """Test that search is case insensitive."""
        # Test both uppercase and lowercase
        response1 = client.get("/spendings/search?q=FOOD")
        response2 = client.get("/spendings/search?q=food")
        
        assert response1.status_code == 200
        assert response2.status_code == 200
        
        # Should return similar results regardless of case
        data1 = response1.json()
        data2 = response2.json()
        assert data1["search_info"]["total_matches"] == data2["search_info"]["total_matches"]

    def test_search_with_whitespace(self, client, sample_spendings):
        """Test search handles extra whitespace."""
        response = client.get("/spendings/search?q=  food  ")
        assert response.status_code == 200
        
        data = response.json()
        assert data["search_info"]["query"] == "food"  # Should be trimmed


class TestSearchPerformance:
    """Test search performance and edge cases."""

    def test_search_empty_database(self, client):
        """Test search on empty database."""
        response = client.get("/spendings/search?q=anything")
        assert response.status_code == 200
        
        data = response.json()
        assert data["data"] == []
        assert data["search_info"]["total_matches"] == 0
        assert data["search_info"]["has_results"] is False

    def test_search_pagination_large_offset(self, client, sample_spendings):
        """Test search with large offset."""
        response = client.get("/spendings/search?q=checking&offset=1000")
        assert response.status_code == 200
        
        data = response.json()
        assert data["pagination"]["offset"] == 1000
        # Should handle large offsets gracefully

    def test_search_large_limit(self, client, sample_spendings):
        """Test search with large limit."""
        response = client.get("/spendings/search?q=checking&limit=500")
        assert response.status_code == 200
        
        data = response.json()
        assert data["pagination"]["limit"] == 500
        # Should handle large limits gracefully