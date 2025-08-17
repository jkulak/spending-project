"""Spending model for tracking expenses."""

from datetime import datetime, UTC
from sqlalchemy import Column, String, Numeric, Text, DateTime, Boolean, UniqueConstraint, CheckConstraint
from sqlalchemy.orm import validates, relationship

from ..base import BaseModel


class Spending(BaseModel):
    """Spending model for tracking expenses."""
    
    # Common ISO-4217 currency codes
    VALID_CURRENCIES = {
        'USD', 'EUR', 'GBP', 'JPY', 'CAD', 'AUD', 'CHF', 'CNY', 'SEK', 'NOK',
        'DKK', 'PLN', 'CZK', 'HUF', 'RUB', 'BRL', 'MXN', 'INR', 'KRW', 'SGD',
        'HKD', 'NZD', 'ZAR', 'TRY', 'THB', 'MYR', 'PHP', 'IDR', 'VND', 'AED'
    }
    
    __tablename__ = "spendings"
    
    amount = Column(Numeric(10, 2), nullable=False)
    category = Column(String(100), nullable=True, index=True)
    datetime = Column(DateTime, nullable=False, default=lambda: datetime.now(UTC), index=True)
    notes = Column(Text, nullable=True)
    currency = Column(String(3), nullable=False, default='USD', index=True)
    
    def __init__(self, **kwargs):
        # Set currency default before validation if not provided
        if 'currency' not in kwargs:
            kwargs['currency'] = 'USD'
        super().__init__(**kwargs)
    
    # Additional fields for import data
    account = Column(String(100), nullable=True, index=True)
    payee = Column(String(200), nullable=True, index=True)
    is_income = Column(Boolean, default=False, nullable=False, index=True)
    cleared = Column(Boolean, default=True, nullable=False)
    
    # Relationship to tags
    tags = relationship(
        "Tag",
        secondary="spending_tags",
        back_populates="spendings"
    )
    
    # Add unique constraint to prevent duplicates
    __table_args__ = (
        UniqueConstraint('amount', 'datetime', 'account', 'payee', 
                        name='uix_spending_duplicate_check'),
    )
    
    @validates('currency')
    def validate_currency(self, key, currency):
        """Validate currency code against ISO-4217 standard."""
        if currency is None or currency == '':
            return 'USD'
        
        if not isinstance(currency, str):
            raise ValueError(f"Currency must be a string, got {type(currency)}")
        
        if len(currency) != 3:
            raise ValueError(f"Currency code must be exactly 3 characters, got '{currency}' ({len(currency)} chars)")
        
        if not currency.isupper():
            raise ValueError(f"Currency code must be uppercase, got '{currency}'")
        
        if currency not in self.VALID_CURRENCIES:
            raise ValueError(f"Invalid currency code '{currency}'. Must be a valid ISO-4217 code.")
        
        return currency
    
    def __repr__(self):
        return f"<Spending(id={self.id}, amount={self.amount}, currency='{self.currency}', category='{self.category}')>"