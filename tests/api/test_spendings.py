"""Tests for spendings API endpoints."""

import pytest
from datetime import date, datetime
from decimal import Decimal


def test_get_spendings_basic(client, sample_spendings):
    """Test basic spendings retrieval."""
    response = client.get("/spendings")
    assert response.status_code == 200
    
    response_data = response.json()
    assert "data" in response_data
    assert "pagination" in response_data
    
    data = response_data["data"]
    assert len(data) == 4
    
    # Check that spendings are sorted by datetime descending by default
    datetimes = [spending["datetime"] for spending in data]
    # Just check the date portion since exact time may vary
    dates = [dt.split('T')[0] for dt in datetimes]
    assert dates == ["2024-01-20", "2024-01-16", "2024-01-15", "2024-01-01"]


def test_get_spendings_sort_by_amount(client, sample_spendings):
    """Test spendings sorted by amount."""
    response = client.get("/spendings?sort_by=amount&order=asc")
    assert response.status_code == 200
    
    response_data = response.json()
    data = response_data["data"]
    amounts = [float(spending["amount"]) for spending in data]
    assert amounts == [-45.67, -25.0, -5.5, 2500.0]


def test_get_spendings_multi_sort(client, sample_spendings):
    """Test spendings with multiple sort fields."""
    response = client.get("/spendings?sort_by=is_income,amount&order=asc,desc")
    assert response.status_code == 200
    
    response_data = response.json()
    data = response_data["data"]
    # Should show expenses first (is_income=False), then income (is_income=True)
    # Within each group, sorted by amount descending
    assert data[0]["amount"] == "-5.50"  # Highest expense
    assert data[1]["amount"] == "-25.00"
    assert data[2]["amount"] == "-45.67"  # Lowest expense
    assert data[3]["amount"] == "2500.00"  # Income


def test_get_spendings_filter_by_category(client, sample_spendings):
    """Test filtering spendings by category."""
    response = client.get("/spendings?category=Food")
    assert response.status_code == 200
    
    response_data = response.json()
    data = response_data["data"]
    assert len(data) == 1
    assert data[0]["category"] == "Food"
    assert data[0]["payee"] == "Grocery Store"


def test_get_spendings_filter_by_income(client, sample_spendings):
    """Test filtering spendings by income status."""
    # Get only expenses
    response = client.get("/spendings?is_income=false")
    assert response.status_code == 200
    
    response_data = response.json()
    data = response_data["data"]
    assert len(data) == 3
    for spending in data:
        assert spending["is_income"] is False
    
    # Get only income
    response = client.get("/spendings?is_income=true")
    assert response.status_code == 200
    
    response_data = response.json()
    data = response_data["data"]
    assert len(data) == 1
    assert data[0]["is_income"] is True


def test_get_spendings_filter_by_date_range(client, sample_spendings):
    """Test filtering spendings by date range."""
    response = client.get("/spendings?date_from=2024-01-15&date_to=2024-01-16")
    assert response.status_code == 200
    
    response_data = response.json()
    data = response_data["data"]
    assert len(data) == 2
    
    # Check datetime field exists and contains expected dates
    datetimes = [spending["datetime"] for spending in data]
    dates = [dt.split('T')[0] for dt in datetimes]
    assert "2024-01-15" in dates
    assert "2024-01-16" in dates


def test_get_spendings_filter_by_amount_range(client, sample_spendings):
    """Test filtering spendings by amount range."""
    # Get spendings between -30 and -5 (expenses in this range)
    response = client.get("/spendings?min_amount=-30&max_amount=-5")
    assert response.status_code == 200
    
    response_data = response.json()
    data = response_data["data"]
    assert len(data) == 2
    
    amounts = [float(spending["amount"]) for spending in data]
    for amount in amounts:
        assert -30 <= amount <= -5


def test_get_spendings_filter_by_account(client, sample_spendings):
    """Test filtering spendings by account."""
    response = client.get("/spendings?account=Checking")
    assert response.status_code == 200
    
    response_data = response.json()
    data = response_data["data"]
    assert len(data) == 4  # All test spendings use "Checking" account
    for spending in data:
        assert spending["account"] == "Checking"


def test_get_spendings_complex_filter(client, sample_spendings):
    """Test complex filtering with multiple parameters."""
    response = client.get(
        "/spendings?category=Food&is_income=false&date_from=2024-01-01&sort_by=amount&order=desc"
    )
    assert response.status_code == 200
    
    response_data = response.json()
    data = response_data["data"]
    assert len(data) == 1
    assert data[0]["category"] == "Food"
    assert data[0]["is_income"] is False


def test_get_spendings_pagination(client, sample_spendings):
    """Test spendings pagination."""
    # Get first 2 spendings
    response = client.get("/spendings?limit=2&offset=0")
    assert response.status_code == 200
    
    response_data = response.json()
    data = response_data["data"]
    assert len(data) == 2
    
    # Get next 2 spendings
    response = client.get("/spendings?limit=2&offset=2")
    assert response.status_code == 200
    
    response_data = response.json()
    data = response_data["data"]
    assert len(data) == 2


def test_get_spending_by_id(client, sample_spendings):
    """Test getting specific spending by ID."""
    # Get first spending from the list
    response = client.get("/spendings")
    response_data = response.json()
    spendings = response_data["data"]
    first_spending = spendings[0]
    
    # Get spending by ID
    response = client.get(f"/spendings/{first_spending['id']}")
    assert response.status_code == 200
    
    data = response.json()
    assert data["id"] == first_spending["id"]
    assert data["payee"] == first_spending["payee"]
    assert data["amount"] == first_spending["amount"]


def test_get_spending_not_found(client, sample_spendings):
    """Test getting non-existent spending."""
    response = client.get("/spendings/999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Spending not found"


def test_get_spendings_invalid_sort_field(client, sample_spendings):
    """Test spendings with invalid sort field."""
    response = client.get("/spendings?sort_by=invalid_field")
    assert response.status_code == 400
    assert "Invalid sort field" in response.json()["detail"]


def test_get_spendings_empty_database(client):
    """Test spendings endpoint with empty database."""
    response = client.get("/spendings")
    assert response.status_code == 200
    response_data = response.json()
    assert response_data["data"] == []
    assert response_data["pagination"]["total"] == 0


def test_spendings_response_structure(client, sample_spendings):
    """Test that spending responses have correct structure."""
    response = client.get("/spendings")
    assert response.status_code == 200
    
    response_data = response.json()
    assert "data" in response_data
    assert "pagination" in response_data
    
    data = response_data["data"]
    spending = data[0]
    
    # Check required fields
    required_fields = [
        "id", "amount", "category", "datetime", "notes",
        "account", "payee", "is_income", "cleared", "created_at", "updated_at"
    ]
    for field in required_fields:
        assert field in spending
    
    # Check data types
    assert isinstance(spending["id"], int)
    assert spending["payee"] is None or isinstance(spending["payee"], str)
    assert isinstance(spending["amount"], str)  # Decimal as string
    assert isinstance(spending["category"], str)
    assert isinstance(spending["datetime"], str)
    assert spending["notes"] is None or isinstance(spending["notes"], str)
    assert isinstance(spending["account"], str)
    assert isinstance(spending["payee"], str)
    assert isinstance(spending["is_income"], bool)
    assert isinstance(spending["cleared"], bool)
    assert isinstance(spending["created_at"], str)
    assert isinstance(spending["updated_at"], str)


def test_get_spendings_datetime_format_validation(client, sample_spendings):
    """Test datetime format validation in filters."""
    # Invalid datetime format should return validation error
    response = client.get("/spendings?datetime_from=invalid-datetime")
    assert response.status_code == 422  # Validation error
    
    # Test legacy date support still works
    response = client.get("/spendings?date_from=invalid-date")
    assert response.status_code == 422  # Validation error