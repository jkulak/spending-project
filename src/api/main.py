"""FastAPI application for spendings tracker."""

from typing import List, Optional, Dict, Any
from datetime import date, datetime
from decimal import Decimal

from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import desc, asc, func

from database.connection import db
from database.models.spending import Spending
from database.models.category import Category


# Response models for pagination
class PaginationInfo:
    def __init__(self, total: int, count: int, offset: int, limit: int):
        self.total = total
        self.count = count
        self.offset = offset
        self.limit = limit
        self.has_next = offset + count < total
        self.has_previous = offset > 0
        self.current_page = (offset // limit) + 1 if limit > 0 else 1
        self.total_pages = ((total - 1) // limit) + 1 if limit > 0 and total > 0 else 1

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total": self.total,
            "count": self.count,
            "offset": self.offset,
            "limit": self.limit,
            "has_next": self.has_next,
            "has_previous": self.has_previous,
            "current_page": self.current_page,
            "total_pages": self.total_pages
        }


class PaginatedResponse:
    def __init__(self, data: List[Dict[str, Any]], pagination: PaginationInfo):
        self.data = data
        self.pagination = pagination

    def to_dict(self) -> Dict[str, Any]:
        return {
            "data": self.data,
            "pagination": self.pagination.to_dict()
        }


app = FastAPI(
    title="Spendings Tracker API",
    description="API for tracking personal expenses and categories",
    version="1.0.0"
)

# Add CORS middleware to allow frontend connections
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",  # React development server
        "http://127.0.0.1:3000",  # Alternative localhost
        "http://localhost:3001",  # Alternative React port
    ],
    allow_credentials=True,
    allow_methods=["*"],  # Allow all HTTP methods
    allow_headers=["*"],  # Allow all headers
)


def get_db_session() -> Session:
    """Dependency to get database session."""
    with db.get_session() as session:
        yield session


# Helper function to parse sorting parameters
def parse_sort_params(sort_by: str, order: str, valid_fields: List[str]):
    """Parse and validate sorting parameters."""
    sort_fields = sort_by.split(',') if sort_by else []
    order_values = order.split(',') if order else []
    
    # Validate sort fields
    for field in sort_fields:
        if field not in valid_fields:
            raise HTTPException(status_code=400, detail=f"Invalid sort field: {field}")
    
    # Extend order values to match sort fields length
    while len(order_values) < len(sort_fields):
        order_values.append('asc')
    
    return list(zip(sort_fields, order_values))


@app.get("/categories", response_model=dict)
def get_categories(
    sort_by: str = Query("name", description="Sort by: name, created_at, updated_at"),
    order: str = Query("asc", description="Sort order: asc, desc"),
    limit: int = Query(100, description="Maximum number of results"),
    offset: int = Query(0, description="Number of results to skip"),
    db: Session = Depends(get_db_session)
):
    """Get all categories with sorting, pagination, and metadata."""
    valid_fields = ["name", "created_at", "updated_at"]
    sort_params = parse_sort_params(sort_by, order, valid_fields)
    
    query = db.query(Category)
    
    # Get total count
    total_count = query.count()
    
    # Apply sorting
    for field, direction in sort_params:
        column = getattr(Category, field)
        if direction.lower() == 'desc':
            query = query.order_by(desc(column))
        else:
            query = query.order_by(asc(column))
    
    # Apply pagination and get results
    categories = query.offset(offset).limit(limit).all()
    data = [category.to_dict() for category in categories]
    
    # Create pagination metadata
    pagination = PaginationInfo(
        total=total_count,
        count=len(data),
        offset=offset,
        limit=limit
    )
    
    # Return paginated response
    response = PaginatedResponse(data=data, pagination=pagination)
    return response.to_dict()


@app.get("/categories/simple", response_model=List[str])
def get_categories_simple(db: Session = Depends(get_db_session)):
    """Get simple list of category names for dropdowns."""
    categories = db.query(Category.name).distinct().order_by(Category.name).all()
    return [category[0] for category in categories if category[0]]


@app.get("/currencies", response_model=List[str])
def get_currencies(db: Session = Depends(get_db_session)):
    """Get list of currency codes used in the database."""
    currencies = db.query(Spending.currency).distinct().order_by(Spending.currency).all()
    return [currency[0] for currency in currencies if currency[0]]


@app.get("/accounts", response_model=List[str])
def get_accounts(db: Session = Depends(get_db_session)):
    """Get list of account names used in the database."""
    accounts = db.query(Spending.account).distinct().order_by(Spending.account).all()
    return [account[0] for account in accounts if account[0]]


@app.get("/categories/{category_id}", response_model=dict)
def get_category(category_id: int, db: Session = Depends(get_db_session)):
    """Get a specific category by ID."""
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    return category.to_dict()


@app.get("/spendings", response_model=dict)
def get_spendings(
    sort_by: str = Query("datetime", description="Sort by: datetime, amount, category, currency, created_at"),
    order: str = Query("desc", description="Sort order: asc, desc"),
    limit: int = Query(100, description="Maximum number of results"),
    offset: int = Query(0, description="Number of results to skip"),
    datetime_from: Optional[datetime] = Query(None, description="Filter by datetime from (YYYY-MM-DD HH:MM:SS)"),
    datetime_to: Optional[datetime] = Query(None, description="Filter by datetime to (YYYY-MM-DD HH:MM:SS)"),
    date_from: Optional[date] = Query(None, description="Filter by date from (YYYY-MM-DD) - legacy support"),
    date_to: Optional[date] = Query(None, description="Filter by date to (YYYY-MM-DD) - legacy support"),
    category: Optional[str] = Query(None, description="Filter by category name"),
    currency: Optional[str] = Query(None, description="Filter by currency code (ISO-4217)"),
    is_income: Optional[bool] = Query(None, description="Filter by income/expense"),
    account: Optional[str] = Query(None, description="Filter by account"),
    min_amount: Optional[Decimal] = Query(None, description="Minimum amount"),
    max_amount: Optional[Decimal] = Query(None, description="Maximum amount"),
    db: Session = Depends(get_db_session)
):
    """Get all spendings with sorting, filtering, and pagination metadata."""
    valid_fields = ["datetime", "amount", "category", "currency", "created_at", "updated_at", "account", "payee", "is_income"]
    sort_params = parse_sort_params(sort_by, order, valid_fields)
    
    # Build the base query with filters
    query = db.query(Spending)
    
    # Apply filters
    if datetime_from:
        query = query.filter(Spending.datetime >= datetime_from)
    if datetime_to:
        query = query.filter(Spending.datetime <= datetime_to)
    # Legacy date support - convert date to datetime range
    if date_from and not datetime_from:
        from datetime import time
        query = query.filter(Spending.datetime >= datetime.combine(date_from, time.min))
    if date_to and not datetime_to:
        from datetime import time
        query = query.filter(Spending.datetime <= datetime.combine(date_to, time.max))
    if category:
        query = query.filter(Spending.category == category)
    if currency:
        query = query.filter(Spending.currency == currency)
    if is_income is not None:
        query = query.filter(Spending.is_income == is_income)
    if account:
        query = query.filter(Spending.account == account)
    if min_amount is not None:
        query = query.filter(Spending.amount >= min_amount)
    if max_amount is not None:
        query = query.filter(Spending.amount <= max_amount)
    
    # Get total count of filtered results (before pagination)
    total_count = query.count()
    
    # Apply sorting
    for field, direction in sort_params:
        column = getattr(Spending, field)
        if direction.lower() == 'desc':
            query = query.order_by(desc(column))
        else:
            query = query.order_by(asc(column))
    
    # Apply pagination and get results
    spendings = query.offset(offset).limit(limit).all()
    data = [spending.to_dict() for spending in spendings]
    
    # Create pagination metadata
    pagination = PaginationInfo(
        total=total_count,
        count=len(data),
        offset=offset,
        limit=limit
    )
    
    # Return paginated response
    response = PaginatedResponse(data=data, pagination=pagination)
    return response.to_dict()


@app.get("/spendings/{spending_id}", response_model=dict)
def get_spending(spending_id: int, db: Session = Depends(get_db_session)):
    """Get a specific spending by ID."""
    spending = db.query(Spending).filter(Spending.id == spending_id).first()
    if not spending:
        raise HTTPException(status_code=404, detail="Spending not found")
    return spending.to_dict()


@app.get("/stats", response_model=dict)
def get_stats(
    datetime_from: Optional[datetime] = Query(None, description="Stats from date/time"),
    datetime_to: Optional[datetime] = Query(None, description="Stats to date/time"),
    db: Session = Depends(get_db_session)
):
    """Get summary statistics for spendings."""
    query = db.query(Spending)
    
    # Apply date filters if provided
    if datetime_from:
        query = query.filter(Spending.datetime >= datetime_from)
    if datetime_to:
        query = query.filter(Spending.datetime <= datetime_to)
    
    # Get basic counts
    total_records = query.count()
    expenses_count = query.filter(Spending.is_income == False).count()
    income_count = query.filter(Spending.is_income == True).count()
    
    # Get totals by currency
    currency_totals = db.query(
        Spending.currency,
        func.sum(Spending.amount).label('total')
    ).filter(
        Spending.datetime >= datetime_from if datetime_from else True,
        Spending.datetime <= datetime_to if datetime_to else True
    ).group_by(Spending.currency).all()
    
    # Format currency totals
    totals_by_currency = {
        currency: float(total) for currency, total in currency_totals
    }
    
    return {
        "total_records": total_records,
        "expenses_count": expenses_count,
        "income_count": income_count,
        "totals_by_currency": totals_by_currency,
        "date_range": {
            "from": datetime_from.isoformat() if datetime_from else None,
            "to": datetime_to.isoformat() if datetime_to else None
        }
    }


@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)