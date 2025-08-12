"""Database models for the spendings application."""

from decimal import Decimal
from datetime import datetime, UTC
from sqlalchemy import Column, String, Numeric, Text, Date
from .base import BaseModel


class Spending(BaseModel):
    """Spending model for tracking expenses."""
    
    __tablename__ = "spendings"
    
    description = Column(String(255), nullable=False, index=True)
    amount = Column(Numeric(10, 2), nullable=False)
    category = Column(String(100), nullable=True, index=True)
    date = Column(Date, nullable=False, default=lambda: datetime.now(UTC).date(), index=True)
    notes = Column(Text, nullable=True)
    
    def __repr__(self):
        return f"<Spending(id={self.id}, description='{self.description}', amount={self.amount})>"


class Category(BaseModel):
    """Category model for organizing spendings."""
    
    __tablename__ = "categories"
    
    name = Column(String(100), nullable=False, unique=True, index=True)
    description = Column(Text, nullable=True)
    color = Column(String(7), nullable=True)  # Hex color code
    
    def __repr__(self):
        return f"<Category(id={self.id}, name='{self.name}')>"