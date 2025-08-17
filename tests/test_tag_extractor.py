"""Tests for tag extraction utility."""

import pytest
import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from importers.tag_extractor import TagExtractor


class TestTagExtractor:
    """Test cases for TagExtractor class."""
    
    def test_extract_tags_single_tag(self):
        """Test extracting a single hashtag from text."""
        text = "Bought coffee #coffee"
        tags = TagExtractor.extract_tags(text)
        assert tags == ["coffee"]
    
    def test_extract_tags_multiple_tags(self):
        """Test extracting multiple hashtags from text."""
        text = "Lunch with friends #food #social #restaurant"
        tags = TagExtractor.extract_tags(text)
        assert sorted(tags) == ["food", "restaurant", "social"]
    
    def test_extract_tags_mixed_content(self):
        """Test extracting tags from text with mixed content."""
        text = "Had a great #breakfast at the new place #food #local cost $15"
        tags = TagExtractor.extract_tags(text)
        assert sorted(tags) == ["breakfast", "food", "local"]
    
    def test_extract_tags_no_tags(self):
        """Test text with no hashtags."""
        text = "Just a regular note without any hashtags"
        tags = TagExtractor.extract_tags(text)
        assert tags == []
    
    def test_extract_tags_empty_string(self):
        """Test empty string input."""
        tags = TagExtractor.extract_tags("")
        assert tags == []
    
    def test_extract_tags_none_input(self):
        """Test None input."""
        tags = TagExtractor.extract_tags(None)
        assert tags == []
    
    def test_extract_tags_non_string_input(self):
        """Test non-string input."""
        tags = TagExtractor.extract_tags(123)
        assert tags == []
    
    def test_extract_tags_with_underscores(self):
        """Test tags with underscores."""
        text = "Testing #tag_with_underscore and #another_tag"
        tags = TagExtractor.extract_tags(text)
        assert sorted(tags) == ["another_tag", "tag_with_underscore"]
    
    def test_extract_tags_with_hyphens(self):
        """Test tags with hyphens."""
        text = "Testing #tag-with-hyphen and #another-one"
        tags = TagExtractor.extract_tags(text)
        assert sorted(tags) == ["another-one", "tag-with-hyphen"]
    
    def test_extract_tags_case_insensitive(self):
        """Test that tags are converted to lowercase."""
        text = "Testing #Food #SOCIAL #Restaurant"
        tags = TagExtractor.extract_tags(text)
        assert sorted(tags) == ["food", "restaurant", "social"]
    
    def test_extract_tags_duplicates_removed(self):
        """Test that duplicate tags are removed."""
        text = "Testing #food and more #food and #social #food"
        tags = TagExtractor.extract_tags(text)
        assert sorted(tags) == ["food", "social"]
    
    def test_extract_tags_alphanumeric_only(self):
        """Test that valid alphanumeric tags are extracted, including partial valid portions."""
        text = "Testing #valid123 #invalid! #also-valid #under_score"
        tags = TagExtractor.extract_tags(text)
        assert sorted(tags) == ["also-valid", "invalid", "under_score", "valid123"]
    
    def test_extract_tags_whitespace_handling(self):
        """Test tag extraction with various whitespace."""
        text = "Text with    #spaced_out   and\n#newline #tab\ttag"
        tags = TagExtractor.extract_tags(text)
        assert sorted(tags) == ["newline", "spaced_out", "tab"]
    
    def test_extract_tags_at_boundaries(self):
        """Test tags at start and end of text."""
        text = "#start middle content #end"
        tags = TagExtractor.extract_tags(text)
        assert sorted(tags) == ["end", "start"]
    
    def test_extract_tags_complex_text(self):
        """Test complex real-world text."""
        text = "Lunch at #italian restaurant with Sarah #food #social. Cost $45.50 #expensive but worth it! #friends"
        tags = TagExtractor.extract_tags(text)
        assert sorted(tags) == ["expensive", "food", "friends", "italian", "social"]


class TestTagValidation:
    """Test cases for tag validation methods."""
    
    def test_validate_tag_name_valid(self):
        """Test validation of valid tag names."""
        assert TagExtractor.validate_tag_name("food") is True
        assert TagExtractor.validate_tag_name("social123") is True
        assert TagExtractor.validate_tag_name("tag_with_underscore") is True
        assert TagExtractor.validate_tag_name("tag-with-hyphen") is True
        assert TagExtractor.validate_tag_name("MiXeD123") is True
    
    def test_validate_tag_name_invalid(self):
        """Test validation of invalid tag names."""
        assert TagExtractor.validate_tag_name("") is False
        assert TagExtractor.validate_tag_name(None) is False
        assert TagExtractor.validate_tag_name(123) is False
        assert TagExtractor.validate_tag_name("tag with spaces") is False
        assert TagExtractor.validate_tag_name("tag!invalid") is False
        assert TagExtractor.validate_tag_name("tag@symbol") is False
        assert TagExtractor.validate_tag_name("   ") is False
    
    def test_validate_tag_name_too_long(self):
        """Test validation of tag names that are too long."""
        long_tag = "a" * 51  # 51 characters
        assert TagExtractor.validate_tag_name(long_tag) is False
        
        max_tag = "a" * 50  # 50 characters (max allowed)
        assert TagExtractor.validate_tag_name(max_tag) is True
    
    def test_validate_tag_name_with_hash_prefix(self):
        """Test validation removes hash prefix."""
        assert TagExtractor.validate_tag_name("#food") is True
        assert TagExtractor.validate_tag_name("##double") is True
    
    def test_clean_tag_name_valid(self):
        """Test cleaning of valid tag names."""
        assert TagExtractor.clean_tag_name("Food") == "food"
        assert TagExtractor.clean_tag_name("#tag") == "tag"
        assert TagExtractor.clean_tag_name("  #SPACED  ") == "spaced"
        assert TagExtractor.clean_tag_name("Mixed123") == "mixed123"
    
    def test_clean_tag_name_invalid(self):
        """Test cleaning of invalid tag names raises ValueError."""
        with pytest.raises(ValueError, match="Tag name must be a non-empty string"):
            TagExtractor.clean_tag_name("")
        
        with pytest.raises(ValueError, match="Tag name must be a non-empty string"):
            TagExtractor.clean_tag_name(None)
        
        with pytest.raises(ValueError, match="Tag name cannot be empty after cleaning"):
            TagExtractor.clean_tag_name("###")
        
        with pytest.raises(ValueError, match="Invalid tag name"):
            TagExtractor.clean_tag_name("invalid tag with spaces")


class TestRemoveTagsFromText:
    """Test cases for removing tags from text."""
    
    def test_remove_tags_single_tag(self):
        """Test removing a single tag from text."""
        text = "Bought coffee #coffee today"
        result = TagExtractor.remove_tags_from_text(text)
        assert result == "Bought coffee today"
    
    def test_remove_tags_multiple_tags(self):
        """Test removing multiple tags from text."""
        text = "Lunch with friends #food #social #restaurant was great"
        result = TagExtractor.remove_tags_from_text(text)
        assert result == "Lunch with friends was great"
    
    def test_remove_tags_no_tags(self):
        """Test text with no tags remains unchanged."""
        text = "Just a regular note without hashtags"
        result = TagExtractor.remove_tags_from_text(text)
        assert result == text
    
    def test_remove_tags_empty_string(self):
        """Test empty string input."""
        result = TagExtractor.remove_tags_from_text("")
        assert result == ""
    
    def test_remove_tags_none_input(self):
        """Test None input."""
        result = TagExtractor.remove_tags_from_text(None)
        assert result == ""
    
    def test_remove_tags_whitespace_cleanup(self):
        """Test that extra whitespace is cleaned up after tag removal."""
        text = "Text   #tag1   with   #tag2   extra    spaces"
        result = TagExtractor.remove_tags_from_text(text)
        assert result == "Text with extra spaces"
    
    def test_remove_tags_at_boundaries(self):
        """Test removing tags at start and end of text."""
        text = "#start some middle content #end"
        result = TagExtractor.remove_tags_from_text(text)
        assert result == "some middle content"
    
    def test_remove_tags_preserve_non_hashtag_hashes(self):
        """Test that non-hashtag hashes are preserved."""
        text = "Password: abc#123 and #tag here"
        result = TagExtractor.remove_tags_from_text(text)
        assert result == "Password: abc#123 and here"