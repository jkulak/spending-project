"""Tests for tag API endpoints."""

import pytest
from fastapi.testclient import TestClient

from database.models.tag import Tag


@pytest.fixture
def sample_tags(db_session):
    """Create sample tags for testing."""
    tags = [
        Tag(name="food", color="#FF0000", description="Food related expenses"),
        Tag(name="transport", color="#00FF00", description="Transportation costs"),
        Tag(name="entertainment", color="#0000FF", description="Fun activities"),
        Tag(name="health", color="#FFFF00", description="Health and medical"),
        Tag(name="shopping", color="#FF00FF", description="General shopping"),
    ]

    for tag in tags:
        db_session.add(tag)
    db_session.commit()

    return tags


class TestGetTags:
    """Test GET /tags endpoint."""

    def test_get_tags_empty(self, client):
        """Test getting tags when none exist."""
        response = client.get("/tags")
        assert response.status_code == 200
        
        data = response.json()
        assert "data" in data
        assert "pagination" in data
        assert data["data"] == []
        assert data["pagination"]["total"] == 0

    def test_get_tags_basic(self, client, sample_tags):
        """Test getting tags with basic response."""
        response = client.get("/tags")
        assert response.status_code == 200
        
        data = response.json()
        assert "data" in data
        assert "pagination" in data
        assert len(data["data"]) == 5
        assert data["pagination"]["total"] == 5

    def test_get_tags_sorting_by_name_asc(self, client, sample_tags):
        """Test sorting tags by name ascending."""
        response = client.get("/tags?sort_by=name&order=asc")
        assert response.status_code == 200
        
        data = response.json()
        tag_names = [tag["name"] for tag in data["data"]]
        assert tag_names == ["entertainment", "food", "health", "shopping", "transport"]

    def test_get_tags_sorting_by_name_desc(self, client, sample_tags):
        """Test sorting tags by name descending."""
        response = client.get("/tags?sort_by=name&order=desc")
        assert response.status_code == 200
        
        data = response.json()
        tag_names = [tag["name"] for tag in data["data"]]
        assert tag_names == ["transport", "shopping", "health", "food", "entertainment"]

    def test_get_tags_pagination(self, client, sample_tags):
        """Test pagination of tags."""
        response = client.get("/tags?limit=2&offset=0")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["data"]) == 2
        assert data["pagination"]["total"] == 5
        assert data["pagination"]["count"] == 2
        assert data["pagination"]["offset"] == 0
        assert data["pagination"]["limit"] == 2
        assert data["pagination"]["has_next"] is True
        assert data["pagination"]["has_previous"] is False

    def test_get_tags_pagination_second_page(self, client, sample_tags):
        """Test second page of pagination."""
        response = client.get("/tags?limit=2&offset=2")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["data"]) == 2
        assert data["pagination"]["total"] == 5
        assert data["pagination"]["count"] == 2
        assert data["pagination"]["offset"] == 2
        assert data["pagination"]["has_next"] is True
        assert data["pagination"]["has_previous"] is True

    def test_get_tags_invalid_sort_field(self, client, sample_tags):
        """Test error on invalid sort field."""
        response = client.get("/tags?sort_by=invalid_field")
        assert response.status_code == 400
        assert "Invalid sort field" in response.json()["detail"]


class TestGetTagsSimple:
    """Test GET /tags/simple endpoint."""

    def test_get_tags_simple_empty(self, client):
        """Test getting simple tags when none exist."""
        response = client.get("/tags/simple")
        assert response.status_code == 200
        assert response.json() == []

    def test_get_tags_simple_basic(self, client, sample_tags):
        """Test getting simple list of tag names."""
        response = client.get("/tags/simple")
        assert response.status_code == 200
        
        tag_names = response.json()
        assert len(tag_names) == 5
        assert sorted(tag_names) == ["entertainment", "food", "health", "shopping", "transport"]


class TestGetTag:
    """Test GET /tags/{tag_id} endpoint."""

    def test_get_tag_success(self, client, sample_tags):
        """Test getting a specific tag by ID."""
        tag_id = sample_tags[0].id
        response = client.get(f"/tags/{tag_id}")
        assert response.status_code == 200
        
        data = response.json()
        assert data["id"] == tag_id
        assert data["name"] == "food"
        assert data["color"] == "#FF0000"
        assert data["description"] == "Food related expenses"

    def test_get_tag_not_found(self, client):
        """Test getting a non-existent tag."""
        response = client.get("/tags/999")
        assert response.status_code == 404
        assert response.json()["detail"] == "Tag not found"


class TestCreateTag:
    """Test POST /tags endpoint."""

    def test_create_tag_success(self, client):
        """Test creating a new tag successfully."""
        tag_data = {
            "name": "testTag",
            "color": "#123456",
            "description": "Test tag description"
        }
        
        response = client.post("/tags", json=tag_data)
        assert response.status_code == 201
        
        data = response.json()
        assert data["name"] == "testtag"  # Should be lowercased
        assert data["color"] == "#123456"
        assert data["description"] == "Test tag description"
        assert "id" in data
        assert "created_at" in data
        assert "updated_at" in data

    def test_create_tag_minimal(self, client):
        """Test creating a tag with minimal data."""
        tag_data = {"name": "minimal"}
        
        response = client.post("/tags", json=tag_data)
        assert response.status_code == 201
        
        data = response.json()
        assert data["name"] == "minimal"
        assert data["color"] is None
        assert data["description"] is None

    def test_create_tag_with_hash_prefix(self, client):
        """Test creating a tag with # prefix in name."""
        tag_data = {"name": "#hashtag"}
        
        response = client.post("/tags", json=tag_data)
        assert response.status_code == 201
        
        data = response.json()
        assert data["name"] == "hashtag"  # # should be removed

    def test_create_tag_duplicate_name(self, client, sample_tags):
        """Test creating a tag with duplicate name."""
        tag_data = {"name": "food"}
        
        response = client.post("/tags", json=tag_data)
        assert response.status_code == 409
        assert "already exists" in response.json()["detail"]

    def test_create_tag_invalid_name_empty(self, client):
        """Test creating a tag with empty name."""
        tag_data = {"name": ""}
        
        response = client.post("/tags", json=tag_data)
        assert response.status_code == 422

    def test_create_tag_invalid_name_too_long(self, client):
        """Test creating a tag with name too long."""
        tag_data = {"name": "a" * 51}  # 51 characters
        
        response = client.post("/tags", json=tag_data)
        assert response.status_code == 422

    def test_create_tag_invalid_name_special_chars(self, client):
        """Test creating a tag with invalid characters."""
        tag_data = {"name": "test@tag"}
        
        response = client.post("/tags", json=tag_data)
        assert response.status_code == 422

    def test_create_tag_invalid_color_format(self, client):
        """Test creating a tag with invalid color format."""
        tag_data = {"name": "test", "color": "invalid"}
        
        response = client.post("/tags", json=tag_data)
        assert response.status_code == 422

    def test_create_tag_invalid_color_length(self, client):
        """Test creating a tag with wrong color length."""
        tag_data = {"name": "test", "color": "#12345"}  # 5 chars instead of 6
        
        response = client.post("/tags", json=tag_data)
        assert response.status_code == 422

    def test_create_tag_color_without_hash(self, client):
        """Test creating a tag with color without # prefix."""
        tag_data = {"name": "test", "color": "123456"}
        
        response = client.post("/tags", json=tag_data)
        assert response.status_code == 201
        
        data = response.json()
        assert data["color"] == "#123456"  # Should add # prefix


class TestUpdateTag:
    """Test PUT /tags/{tag_id} endpoint."""

    def test_update_tag_success(self, client, sample_tags):
        """Test updating a tag successfully."""
        tag_id = sample_tags[0].id
        update_data = {
            "name": "updated_food",
            "color": "#ABCDEF",
            "description": "Updated description"
        }
        
        response = client.put(f"/tags/{tag_id}", json=update_data)
        assert response.status_code == 200
        
        data = response.json()
        assert data["name"] == "updated_food"
        assert data["color"] == "#ABCDEF"
        assert data["description"] == "Updated description"

    def test_update_tag_partial(self, client, sample_tags):
        """Test partial update of a tag."""
        tag_id = sample_tags[0].id
        update_data = {"color": "#FEDCBA"}
        
        response = client.put(f"/tags/{tag_id}", json=update_data)
        assert response.status_code == 200
        
        data = response.json()
        assert data["name"] == "food"  # Unchanged
        assert data["color"] == "#FEDCBA"  # Updated
        assert data["description"] == "Food related expenses"  # Unchanged

    def test_update_tag_not_found(self, client):
        """Test updating a non-existent tag."""
        update_data = {"name": "nonexistent"}
        
        response = client.put("/tags/999", json=update_data)
        assert response.status_code == 404
        assert response.json()["detail"] == "Tag not found"

    def test_update_tag_duplicate_name(self, client, sample_tags):
        """Test updating a tag with duplicate name."""
        tag_id = sample_tags[0].id
        update_data = {"name": "transport"}  # Name of another existing tag
        
        response = client.put(f"/tags/{tag_id}", json=update_data)
        assert response.status_code == 409
        assert "already exists" in response.json()["detail"]

    def test_update_tag_same_name(self, client, sample_tags):
        """Test updating a tag with the same name (should succeed)."""
        tag_id = sample_tags[0].id
        update_data = {"name": "food", "description": "Updated description"}
        
        response = client.put(f"/tags/{tag_id}", json=update_data)
        assert response.status_code == 200
        
        data = response.json()
        assert data["name"] == "food"
        assert data["description"] == "Updated description"

    def test_update_tag_invalid_name(self, client, sample_tags):
        """Test updating a tag with invalid name."""
        tag_id = sample_tags[0].id
        update_data = {"name": ""}
        
        response = client.put(f"/tags/{tag_id}", json=update_data)
        assert response.status_code == 422

    def test_update_tag_invalid_color(self, client, sample_tags):
        """Test updating a tag with invalid color."""
        tag_id = sample_tags[0].id
        update_data = {"color": "invalid"}
        
        response = client.put(f"/tags/{tag_id}", json=update_data)
        assert response.status_code == 422


class TestDeleteTag:
    """Test DELETE /tags/{tag_id} endpoint."""

    def test_delete_tag_success(self, client, sample_tags):
        """Test deleting a tag successfully."""
        tag_id = sample_tags[0].id
        
        response = client.delete(f"/tags/{tag_id}")
        assert response.status_code == 204
        
        # Verify tag is deleted
        get_response = client.get(f"/tags/{tag_id}")
        assert get_response.status_code == 404

    def test_delete_tag_not_found(self, client):
        """Test deleting a non-existent tag."""
        response = client.delete("/tags/999")
        assert response.status_code == 404
        assert response.json()["detail"] == "Tag not found"

    def test_delete_tag_verify_total_count(self, client, sample_tags):
        """Test that total count decreases after deletion."""
        # Get initial count
        response = client.get("/tags")
        initial_count = response.json()["pagination"]["total"]
        
        # Delete a tag
        tag_id = sample_tags[0].id
        delete_response = client.delete(f"/tags/{tag_id}")
        assert delete_response.status_code == 204
        
        # Verify count decreased
        response = client.get("/tags")
        new_count = response.json()["pagination"]["total"]
        assert new_count == initial_count - 1