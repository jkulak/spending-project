"""Spending model for tracking expenses."""

from datetime import datetime, UTC
from sqlalchemy import Column, String, Numeric, Text, DateTime, Boolean, UniqueConstraint

from ..base import BaseModel


class Spending(BaseModel):
    """Spending model for tracking expenses."""
    
    __tablename__ = "spendings"
    
    amount = Column(Numeric(10, 2), nullable=False)
    category = Column(String(100), nullable=True, index=True)
    datetime = Column(DateTime, nullable=False, default=lambda: datetime.now(UTC), index=True)
    notes = Column(Text, nullable=True)
    
    # Additional fields for import data
    account = Column(String(100), nullable=True, index=True)
    payee = Column(String(200), nullable=True, index=True)
    is_income = Column(Boolean, default=False, nullable=False, index=True)
    cleared = Column(Boolean, default=True, nullable=False)
    
    # Add unique constraint to prevent duplicates
    __table_args__ = (
        UniqueConstraint('amount', 'datetime', 'account', 'payee', 
                        name='uix_spending_duplicate_check'),
    )
    
    def __repr__(self):
        return f"<Spending(id={self.id}, amount={self.amount}, category='{self.category}')>"