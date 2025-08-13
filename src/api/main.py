"""FastAPI application for spendings tracker."""

from typing import List, Optional
from datetime import date, datetime
from decimal import Decimal

from fastapi import FastAPI, HTTPException, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc, asc

from database.connection import db
from database.models.spending import Spending
from database.models.category import Category


app = FastAPI(
    title="Spendings Tracker API",
    description="API for tracking personal expenses and categories",
    version="1.0.0"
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


@app.get("/categories", response_model=List[dict])
def get_categories(
    sort_by: str = Query("name", description="Sort by: name, created_at, updated_at"),
    order: str = Query("asc", description="Sort order: asc, desc"),
    limit: int = Query(100, description="Maximum number of results"),
    offset: int = Query(0, description="Number of results to skip"),
    db: Session = Depends(get_db_session)
):
    """Get all categories with sorting and pagination."""
    valid_fields = ["name", "created_at", "updated_at"]
    sort_params = parse_sort_params(sort_by, order, valid_fields)
    
    query = db.query(Category)
    
    # Apply sorting
    for field, direction in sort_params:
        column = getattr(Category, field)
        if direction.lower() == 'desc':
            query = query.order_by(desc(column))
        else:
            query = query.order_by(asc(column))
    
    categories = query.offset(offset).limit(limit).all()
    return [category.to_dict() for category in categories]


@app.get("/categories/{category_id}", response_model=dict)
def get_category(category_id: int, db: Session = Depends(get_db_session)):
    """Get a specific category by ID."""
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    return category.to_dict()


@app.get("/spendings", response_model=List[dict])
def get_spendings(
    sort_by: str = Query("datetime", description="Sort by: datetime, amount, category, created_at"),
    order: str = Query("desc", description="Sort order: asc, desc"),
    limit: int = Query(100, description="Maximum number of results"),
    offset: int = Query(0, description="Number of results to skip"),
    datetime_from: Optional[datetime] = Query(None, description="Filter by datetime from (YYYY-MM-DD HH:MM:SS)"),
    datetime_to: Optional[datetime] = Query(None, description="Filter by datetime to (YYYY-MM-DD HH:MM:SS)"),
    date_from: Optional[date] = Query(None, description="Filter by date from (YYYY-MM-DD) - legacy support"),
    date_to: Optional[date] = Query(None, description="Filter by date to (YYYY-MM-DD) - legacy support"),
    category: Optional[str] = Query(None, description="Filter by category name"),
    is_income: Optional[bool] = Query(None, description="Filter by income/expense"),
    account: Optional[str] = Query(None, description="Filter by account"),
    min_amount: Optional[Decimal] = Query(None, description="Minimum amount"),
    max_amount: Optional[Decimal] = Query(None, description="Maximum amount"),
    db: Session = Depends(get_db_session)
):
    """Get all spendings with sorting, filtering, and pagination."""
    valid_fields = ["datetime", "amount", "category", "created_at", "updated_at", "account", "payee", "is_income"]
    sort_params = parse_sort_params(sort_by, order, valid_fields)
    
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
    if is_income is not None:
        query = query.filter(Spending.is_income == is_income)
    if account:
        query = query.filter(Spending.account == account)
    if min_amount is not None:
        query = query.filter(Spending.amount >= min_amount)
    if max_amount is not None:
        query = query.filter(Spending.amount <= max_amount)
    
    # Apply sorting
    for field, direction in sort_params:
        column = getattr(Spending, field)
        if direction.lower() == 'desc':
            query = query.order_by(desc(column))
        else:
            query = query.order_by(asc(column))
    
    spendings = query.offset(offset).limit(limit).all()
    return [spending.to_dict() for spending in spendings]


@app.get("/spendings/{spending_id}", response_model=dict)
def get_spending(spending_id: int, db: Session = Depends(get_db_session)):
    """Get a specific spending by ID."""
    spending = db.query(Spending).filter(Spending.id == spending_id).first()
    if not spending:
        raise HTTPException(status_code=404, detail="Spending not found")
    return spending.to_dict()


@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)