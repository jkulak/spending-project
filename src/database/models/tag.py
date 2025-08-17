"""Tag model for categorizing spendings with hashtags."""

from sqlalchemy import Column, String, Text, Table, ForeignKey
from sqlalchemy.orm import relationship, validates

from ..base import BaseModel, Base


# Association table for many-to-many relationship between Spending and Tag
spending_tag_association = Table(
    'spending_tags',
    Base.metadata,
    Column('spending_id', ForeignKey('spendings.id'), primary_key=True),
    Column('tag_id', ForeignKey('tags.id'), primary_key=True)
)


class Tag(BaseModel):
    """Tag model for categorizing spendings with hashtags."""
    
    __tablename__ = "tags"
    
    name = Column(String(50), nullable=False, unique=True, index=True)
    color = Column(String(7), nullable=True)  # Hex color code
    description = Column(Text, nullable=True)
    
    # Relationship to spendings
    spendings = relationship(
        "Spending",
        secondary=spending_tag_association,
        back_populates="tags"
    )
    
    @validates('name')
    def validate_name(self, key, name):
        """Validate tag name."""
        if not name:
            raise ValueError("Tag name cannot be empty")
        
        if not isinstance(name, str):
            raise ValueError(f"Tag name must be a string, got {type(name)}")
        
        # Clean the name - remove # prefix if present, convert to lowercase
        cleaned_name = name.lstrip('#').lower().strip()
        
        if not cleaned_name:
            raise ValueError("Tag name cannot be empty after cleaning")
        
        if len(cleaned_name) > 50:
            raise ValueError(f"Tag name must be 50 characters or less, got {len(cleaned_name)} characters")
        
        # Check for valid characters (alphanumeric, underscore, hyphen)
        if not cleaned_name.replace('_', '').replace('-', '').isalnum():
            raise ValueError(f"Tag name '{cleaned_name}' contains invalid characters. Only alphanumeric, underscore, and hyphen are allowed")
        
        return cleaned_name
    
    @validates('color')
    def validate_color(self, key, color):
        """Validate hex color code."""
        if color is None:
            return None
        
        if not isinstance(color, str):
            raise ValueError(f"Color must be a string, got {type(color)}")
        
        # Remove # prefix if present
        color = color.lstrip('#')
        
        if len(color) != 6:
            raise ValueError(f"Color must be a 6-character hex code, got '{color}' ({len(color)} characters)")
        
        try:
            int(color, 16)
        except ValueError:
            raise ValueError(f"Color '{color}' is not a valid hex color code")
        
        return f"#{color.upper()}"
    
    def __repr__(self):
        return f"<Tag(id={self.id}, name='{self.name}', color='{self.color}')>"