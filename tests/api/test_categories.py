"""Tests for categories API endpoints."""


def test_get_categories_basic(client, sample_categories):
    """Test basic categories retrieval."""
    response = client.get("/categories")
    assert response.status_code == 200
    
    response_data = response.json()
    assert "data" in response_data
    assert "pagination" in response_data
    
    data = response_data["data"]
    assert len(data) == 3
    
    # Check that categories are sorted by name by default
    names = [cat["name"] for cat in data]
    assert names == ["Entertainment", "Food", "Transport"]


def test_get_categories_with_sorting(client, sample_categories):
    """Test categories with custom sorting."""
    # Sort by name descending
    response = client.get("/categories?sort_by=name&order=desc")
    assert response.status_code == 200
    
    response_data = response.json()
    data = response_data["data"]
    names = [cat["name"] for cat in data]
    assert names == ["Transport", "Food", "Entertainment"]


def test_get_categories_with_pagination(client, sample_categories):
    """Test categories with pagination."""
    # Get first 2 categories
    response = client.get("/categories?limit=2&offset=0")
    assert response.status_code == 200
    
    response_data = response.json()
    data = response_data["data"]
    assert len(data) == 2
    
    # Get next category
    response = client.get("/categories?limit=1&offset=2")
    assert response.status_code == 200
    
    response_data = response.json()
    data = response_data["data"]
    assert len(data) == 1
    assert data[0]["name"] == "Transport"


def test_get_category_by_id(client, sample_categories):
    """Test getting specific category by ID."""
    # Get the first category from the database
    response = client.get("/categories")
    response_data = response.json()
    categories = response_data["data"]
    first_category = categories[0]
    
    # Get category by ID
    response = client.get(f"/categories/{first_category['id']}")
    assert response.status_code == 200
    
    data = response.json()
    assert data["id"] == first_category["id"]
    assert data["name"] == first_category["name"]
    assert data["description"] == first_category["description"]
    assert data["color"] == first_category["color"]


def test_get_category_not_found(client, sample_categories):
    """Test getting non-existent category."""
    response = client.get("/categories/999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Category not found"


def test_get_categories_invalid_sort_field(client, sample_categories):
    """Test categories with invalid sort field."""
    response = client.get("/categories?sort_by=invalid_field")
    assert response.status_code == 400
    assert "Invalid sort field" in response.json()["detail"]


def test_get_categories_empty_database(client):
    """Test categories endpoint with empty database."""
    response = client.get("/categories")
    assert response.status_code == 200
    response_data = response.json()
    assert response_data["data"] == []
    assert response_data["pagination"]["total"] == 0


def test_categories_response_structure(client, sample_categories):
    """Test that category responses have correct structure."""
    response = client.get("/categories")
    assert response.status_code == 200
    
    response_data = response.json()
    assert "data" in response_data
    assert "pagination" in response_data
    
    data = response_data["data"]
    category = data[0]
    
    # Check required fields
    required_fields = ["id", "name", "description", "color", "created_at", "updated_at"]
    for field in required_fields:
        assert field in category
    
    # Check data types
    assert isinstance(category["id"], int)
    assert isinstance(category["name"], str)
    assert category["description"] is None or isinstance(category["description"], str)
    assert category["color"] is None or isinstance(category["color"], str)
    assert isinstance(category["created_at"], str)
    assert isinstance(category["updated_at"], str)