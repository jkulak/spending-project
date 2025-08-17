"""Tag extraction utility for parsing hashtags from text."""

import re
from typing import List, Set


class TagExtractor:
    """Utility class for extracting hashtags from text."""
    
    # Regex pattern for hashtags - supports alphanumeric, underscore, hyphen
    # Must start with # and have at least one character after
    # Uses word boundary to ensure we don't capture partial tags
    TAG_PATTERN = re.compile(r'(?<![a-zA-Z0-9_-])#([a-zA-Z0-9_-]+)(?![a-zA-Z0-9_-])')
    
    @classmethod
    def extract_tags(cls, text: str) -> List[str]:
        """Extract hashtags from text.
        
        Args:
            text: Input text to extract tags from
            
        Returns:
            List of unique tag names (without # prefix, lowercased)
        """
        if not text or not isinstance(text, str):
            return []
        
        # Find all hashtag matches
        matches = cls.TAG_PATTERN.findall(text)
        
        # Clean and deduplicate tags
        unique_tags = set()
        for match in matches:
            # Convert to lowercase and strip whitespace
            cleaned_tag = match.lower().strip()
            
            # Skip empty tags
            if cleaned_tag:
                unique_tags.add(cleaned_tag)
        
        # Return sorted list for consistent output
        return sorted(list(unique_tags))
    
    @classmethod
    def validate_tag_name(cls, tag_name: str) -> bool:
        """Validate if a tag name is valid.
        
        Args:
            tag_name: Tag name to validate (without # prefix)
            
        Returns:
            True if tag name is valid, False otherwise
        """
        if not tag_name or not isinstance(tag_name, str):
            return False
        
        # Remove any # prefix if present
        cleaned_name = tag_name.lstrip('#').strip()
        
        if not cleaned_name:
            return False
        
        # Check length
        if len(cleaned_name) > 50:
            return False
        
        # Check for valid characters (alphanumeric, underscore, hyphen)
        if not cleaned_name.replace('_', '').replace('-', '').isalnum():
            return False
        
        return True
    
    @classmethod
    def clean_tag_name(cls, tag_name: str) -> str:
        """Clean and normalize a tag name.
        
        Args:
            tag_name: Raw tag name to clean
            
        Returns:
            Cleaned tag name (lowercased, no # prefix)
            
        Raises:
            ValueError: If tag name is invalid after cleaning
        """
        if not tag_name or not isinstance(tag_name, str):
            raise ValueError("Tag name must be a non-empty string")
        
        # Remove whitespace, then # prefix if present, convert to lowercase
        cleaned_name = tag_name.strip().lstrip('#').lower().strip()
        
        if not cleaned_name:
            raise ValueError("Tag name cannot be empty after cleaning")
        
        if not cls.validate_tag_name(cleaned_name):
            raise ValueError(f"Invalid tag name: '{cleaned_name}'")
        
        return cleaned_name
    
    @classmethod
    def remove_tags_from_text(cls, text: str) -> str:
        """Remove hashtags from text while preserving the rest.
        
        Args:
            text: Input text to remove tags from
            
        Returns:
            Text with hashtags removed, whitespace normalized
        """
        if not text or not isinstance(text, str):
            return text or ""
        
        # Remove hashtags
        text_without_tags = cls.TAG_PATTERN.sub('', text)
        
        # Clean up extra whitespace
        cleaned_text = ' '.join(text_without_tags.split())
        
        return cleaned_text