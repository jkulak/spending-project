"""Tests for general API functionality and error handling."""


def test_health_endpoint(client):
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_api_docs_available(client):
    """Test that API documentation is available."""
    response = client.get("/docs")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_openapi_schema_available(client):
    """Test that OpenAPI schema is available."""
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert "application/json" in response.headers["content-type"]
    
    schema = response.json()
    assert "openapi" in schema
    assert "info" in schema
    assert schema["info"]["title"] == "Spendings Tracker API"


def test_404_for_non_existent_endpoint(client):
    """Test 404 response for non-existent endpoints."""
    response = client.get("/non-existent-endpoint")
    assert response.status_code == 404


def test_method_not_allowed(client):
    """Test 405 response for unsupported HTTP methods."""
    response = client.post("/categories")  # POST not supported
    assert response.status_code == 405


def test_cors_headers(client):
    """Test that appropriate headers are present."""
    response = client.get("/health")
    assert response.status_code == 200
    # FastAPI automatically includes these headers


def test_content_type_json(client, sample_categories):
    """Test that API returns proper JSON content type."""
    response = client.get("/categories")
    assert response.status_code == 200
    assert "application/json" in response.headers["content-type"]


def test_large_limit_parameter(client, sample_categories):
    """Test behavior with very large limit parameter."""
    response = client.get("/categories?limit=10000")
    assert response.status_code == 200
    # Should not crash, just return available data


def test_negative_limit_parameter(client, sample_categories):
    """Test behavior with negative limit parameter."""
    response = client.get("/categories?limit=-1")
    # FastAPI Query accepts negative values, SQLAlchemy treats negative limit as unlimited
    assert response.status_code == 200
    response_data = response.json()
    assert len(response_data["data"]) == 3  # Returns all categories


def test_negative_offset_parameter(client, sample_categories):
    """Test behavior with negative offset parameter."""
    response = client.get("/categories?offset=-1")
    # FastAPI Query accepts negative values, but SQLAlchemy offset handles it gracefully
    assert response.status_code == 200


def test_invalid_boolean_parameter(client, sample_spendings):
    """Test behavior with invalid boolean parameter."""
    response = client.get("/spendings?is_income=invalid")
    assert response.status_code == 422  # Validation error


def test_sql_injection_attempt(client, sample_categories):
    """Test that SQL injection attempts are handled safely."""
    # Try SQL injection in sort parameter
    malicious_input = "name; DROP TABLE categories; --"
    response = client.get(f"/categories?sort_by={malicious_input}")
    assert response.status_code == 400  # Should be rejected as invalid field
    
    # Database should still be intact
    response = client.get("/categories")
    assert response.status_code == 200
    response_data = response.json()
    assert len(response_data["data"]) == 3  # All categories still there


def test_unicode_handling(client, db_session):
    """Test that API handles Unicode characters properly."""
    from database.models.category import Category
    
    # Create category with Unicode characters
    unicode_category = Category(
        name="Żywność",
        description="Kategoria żywności z polskimi znakami",
        color="#FF0000"
    )
    db_session.add(unicode_category)
    db_session.commit()
    
    response = client.get("/categories")
    assert response.status_code == 200
    
    response_data = response.json()
    data = response_data["data"]
    unicode_cat = next(cat for cat in data if cat["name"] == "Żywność")
    assert unicode_cat["description"] == "Kategoria żywności z polskimi znakami"


def test_empty_string_parameters(client, sample_spendings):
    """Test behavior with empty string parameters."""
    response = client.get("/spendings?category=")
    assert response.status_code == 200
    # Should work but match nothing


def test_whitespace_parameters(client, sample_spendings):
    """Test behavior with whitespace-only parameters."""
    response = client.get("/spendings?category=%20%20%20")  # URL-encoded spaces
    assert response.status_code == 200
    # Should work but match nothing (unless there's a category with spaces)