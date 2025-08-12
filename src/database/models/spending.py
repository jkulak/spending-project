"""Spending model for tracking expenses."""

from datetime import datetime, UTC
from sqlalchemy import Column, String, Numeric, Text, Date

from ..base import BaseModel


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