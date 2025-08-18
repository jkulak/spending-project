"""Spending model for tracking expenses."""

from datetime import datetime, UTC
from sqlalchemy import Column, String, Numeric, Text, DateTime, Boolean, UniqueConstraint, CheckConstraint, func, or_, case, literal
from sqlalchemy.orm import validates, relationship

from ..base import BaseModel

# For SQLite compatibility, always use Text for search_vector column
# The search functionality will handle PostgreSQL vs SQLite differences at runtime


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
    
    # Full-text search vector (automatically maintained by database triggers in PostgreSQL)
    # For SQLite, this will be a Text column that can be used for basic search
    search_vector = Column(Text, nullable=True, index=True)
    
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
    
    @classmethod
    def search(cls, session, query_text, limit=100, offset=0):
        """Search spendings using full-text search.
        
        Args:
            session: SQLAlchemy session
            query_text: Search query string
            limit: Maximum number of results
            offset: Number of results to skip
            
        Returns:
            List of (Spending, rank) tuples sorted by relevance
        """
        if not query_text or not query_text.strip():
            return []
        
        # Check database dialect to determine search strategy
        engine = session.get_bind()
        if hasattr(engine, 'dialect') and engine.dialect.name == 'postgresql':
            # Use PostgreSQL full-text search with tsvector AND partial matching
            try:
                search_query = func.plainto_tsquery('english', query_text.strip())
                query_lower = query_text.strip().lower()
                
                # Combine full-text search with partial text search
                # Higher rank for exact tsvector matches, lower rank for partial matches
                
                results = session.query(
                    cls,
                    case(
                        (cls.search_vector.op('::tsvector').op('@@')(search_query), 
                         func.ts_rank(cls.search_vector.op('::tsvector'), search_query) + 1.0),
                        else_=literal(0.5)
                    ).label('rank')
                ).filter(
                    or_(
                        # Full-text search match (higher priority)
                        cls.search_vector.op('::tsvector').op('@@')(search_query),
                        # Partial text search in notes (lower priority)
                        func.lower(func.coalesce(cls.notes, '')).contains(query_lower),
                        # Partial text search in category
                        func.lower(func.coalesce(cls.category, '')).contains(query_lower),
                        # Partial text search in payee
                        func.lower(func.coalesce(cls.payee, '')).contains(query_lower),
                        # Partial text search in account
                        func.lower(func.coalesce(cls.account, '')).contains(query_lower),
                    )
                ).order_by(
                    case(
                        (cls.search_vector.op('::tsvector').op('@@')(search_query), 
                         func.ts_rank(cls.search_vector.op('::tsvector'), search_query) + 1.0),
                        else_=literal(0.5)
                    ).desc()
                ).offset(offset).limit(limit).all()
                
                return results
            except Exception:
                # Fall back to basic search if PostgreSQL search fails
                pass
        
        # Fallback to basic text search for SQLite and other databases
        query = query_text.strip().lower()
        # Use a simple numeric value instead of func.literal for SQLite compatibility
        from sqlalchemy.sql import text
        
        # Build a search across multiple fields
        search_fields = [
            func.lower(func.coalesce(cls.notes, '')),
            func.lower(func.coalesce(cls.category, '')),
            func.lower(func.coalesce(cls.payee, '')),
            func.lower(func.coalesce(cls.account, '')),
            func.lower(func.coalesce(cls.currency, '')),
            func.cast(cls.amount, String)
        ]
        
        # Create OR conditions for each field containing the query
        conditions = []
        for field in search_fields:
            conditions.append(field.contains(query))
        
        results = session.query(cls, text('1.0 as rank')).filter(
            or_(*conditions)
        ).offset(offset).limit(limit).all()
        return results
    
    @classmethod
    def search_count(cls, session, query_text):
        """Count total search results for a query.
        
        Args:
            session: SQLAlchemy session
            query_text: Search query string
            
        Returns:
            Total number of matching records
        """
        if not query_text or not query_text.strip():
            return 0
        
        # Check database dialect to determine search strategy
        engine = session.get_bind()
        if hasattr(engine, 'dialect') and engine.dialect.name == 'postgresql':
            # Use PostgreSQL full-text search with tsvector AND partial matching
            try:
                search_query = func.plainto_tsquery('english', query_text.strip())
                query_lower = query_text.strip().lower()
                
                return session.query(cls).filter(
                    or_(
                        # Full-text search match
                        cls.search_vector.op('::tsvector').op('@@')(search_query),
                        # Partial text search in notes
                        func.lower(func.coalesce(cls.notes, '')).contains(query_lower),
                        # Partial text search in category
                        func.lower(func.coalesce(cls.category, '')).contains(query_lower),
                        # Partial text search in payee
                        func.lower(func.coalesce(cls.payee, '')).contains(query_lower),
                        # Partial text search in account
                        func.lower(func.coalesce(cls.account, '')).contains(query_lower),
                    )
                ).count()
            except Exception:
                # Fall back to basic search if PostgreSQL search fails
                pass
        
        # Fallback to basic text search for SQLite and other databases
        query = query_text.strip().lower()
        
        # Build a search across multiple fields
        search_fields = [
            func.lower(func.coalesce(cls.notes, '')),
            func.lower(func.coalesce(cls.category, '')),
            func.lower(func.coalesce(cls.payee, '')),
            func.lower(func.coalesce(cls.account, '')),
            func.lower(func.coalesce(cls.currency, '')),
            func.cast(cls.amount, String)
        ]
        
        # Create OR conditions for each field containing the query
        conditions = []
        for field in search_fields:
            conditions.append(field.contains(query))
        
        return session.query(cls).filter(
            or_(*conditions)
        ).count()
    
    def __repr__(self):
        return f"<Spending(id={self.id}, amount={self.amount}, currency='{self.currency}', category='{self.category}')>"