"""Category model for organizing spendings."""

from sqlalchemy import Column, String, Text

from ..base import BaseModel


class Category(BaseModel):
    """Category model for organizing spendings."""
    
    __tablename__ = "categories"
    
    name = Column(String(100), nullable=False, unique=True, index=True)
    description = Column(Text, nullable=True)
    color = Column(String(7), nullable=True)  # Hex color code
    
    def __repr__(self):
        return f"<Category(id={self.id}, name='{self.name}')>"