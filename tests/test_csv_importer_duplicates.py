"""Tests for CSV importer duplicate handling."""

import pytest
import tempfile
import os
from datetime import datetime
from decimal import Decimal

import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from database import db
from database.models import Spending, Category
from importers.csv_importer import CSVImporter


@pytest.fixture
def test_db():
    """Create test database."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    from database.base import Base
    
    # Create test database engine
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    
    # Create all tables
    Base.metadata.create_all(bind=engine)
    
    # Override global db connection
    original_engine = db._engine
    original_session_factory = db._session_factory
    db._engine = engine
    db._session_factory = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    
    yield
    
    # Cleanup
    Base.metadata.drop_all(bind=engine)
    db._engine = original_engine
    db._session_factory = original_session_factory


@pytest.fixture
def sample_csv_content():
    """Sample CSV content for testing."""
    return """Date&Time,Account,Category,Payee/Place,Amount,Cleared,Note
01/01/2023 10:00,Checking,Food,Grocery Store,-50.00,True,Weekly groceries
01/02/2023 15:30,Savings,Income,Salary,2000.00,True,Monthly salary
01/03/2023 09:15,Credit Card,Transport,Gas Station,-35.50,True,Fuel
"""


@pytest.fixture
def duplicate_csv_content():
    """CSV content with duplicate entries."""
    return """Date&Time,Account,Category,Payee/Place,Amount,Cleared,Note
01/01/2023 10:00,Checking,Food,Grocery Store,-50.00,True,Weekly groceries
01/02/2023 15:30,Savings,Income,Salary,2000.00,True,Monthly salary
01/01/2023 10:00,Checking,Food,Grocery Store,-50.00,True,Weekly groceries
01/03/2023 09:15,Credit Card,Transport,Gas Station,-35.50,True,Fuel
01/02/2023 15:30,Savings,Income,Salary,2000.00,True,Monthly salary
01/04/2023 12:00,Checking,Food,Restaurant,-25.00,True,Lunch
"""


def create_temp_csv(content: str) -> str:
    """Create temporary CSV file with given content."""
    temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False)
    temp_file.write(content)
    temp_file.close()
    return temp_file.name


def test_initial_import_no_duplicates(test_db, sample_csv_content):
    """Test initial import with no duplicates."""
    csv_file = create_temp_csv(sample_csv_content)
    
    try:
        importer = CSVImporter()
        result = importer.import_file(csv_file)
        
        assert result['success'] is True
        assert result['stats']['success_count'] == 3
        assert result['stats']['error_count'] == 0
        
        # Verify records in database
        with db.get_session() as session:
            spendings = session.query(Spending).all()
            assert len(spendings) == 3
            
    finally:
        os.unlink(csv_file)


def test_import_with_duplicates_should_skip(test_db, duplicate_csv_content):
    """Test import with duplicate entries - should skip duplicates."""
    csv_file = create_temp_csv(duplicate_csv_content)
    
    try:
        importer = CSVImporter()
        result = importer.import_file(csv_file)
        
        # Should successfully import unique records and skip duplicates
        assert result['success'] is True
        assert result['stats']['success_count'] == 4  # 4 unique records
        assert result['stats']['skipped_count'] == 2   # 2 duplicates skipped
        
        # Verify only unique records in database
        with db.get_session() as session:
            spendings = session.query(Spending).all()
            assert len(spendings) == 4
            
            # Verify specific records exist (no duplicates)
            grocery_records = session.query(Spending).filter(
                Spending.payee == 'Grocery Store'
            ).all()
            assert len(grocery_records) == 1
            
            salary_records = session.query(Spending).filter(
                Spending.payee == 'Salary'
            ).all()
            assert len(salary_records) == 1
            
    finally:
        os.unlink(csv_file)


def test_reimport_same_file_should_skip_all(test_db, sample_csv_content):
    """Test re-importing the same file - should skip all records."""
    csv_file = create_temp_csv(sample_csv_content)
    
    try:
        importer = CSVImporter()
        
        # First import
        result1 = importer.import_file(csv_file)
        assert result1['success'] is True
        assert result1['stats']['success_count'] == 3
        
        # Second import of same file
        importer2 = CSVImporter()
        result2 = importer2.import_file(csv_file)
        assert result2['success'] is True
        assert result2['stats']['success_count'] == 0  # No new records
        assert result2['stats']['skipped_count'] == 3  # All skipped
        
        # Verify still only 3 records in database
        with db.get_session() as session:
            spendings = session.query(Spending).all()
            assert len(spendings) == 3
            
    finally:
        os.unlink(csv_file)


def test_partial_duplicates_mixed_import(test_db):
    """Test import where some records are duplicates and some are new."""
    first_csv = """Date&Time,Account,Category,Payee/Place,Amount,Cleared,Note
01/01/2023 10:00,Checking,Food,Grocery Store,-50.00,True,Weekly groceries
01/02/2023 15:30,Savings,Income,Salary,2000.00,True,Monthly salary
"""
    
    second_csv = """Date&Time,Account,Category,Payee/Place,Amount,Cleared,Note
01/01/2023 10:00,Checking,Food,Grocery Store,-50.00,True,Weekly groceries
01/03/2023 09:15,Credit Card,Transport,Gas Station,-35.50,True,Fuel
01/04/2023 12:00,Checking,Food,Restaurant,-25.00,True,Lunch
"""
    
    csv_file1 = create_temp_csv(first_csv)
    csv_file2 = create_temp_csv(second_csv)
    
    try:
        # First import
        importer1 = CSVImporter()
        result1 = importer1.import_file(csv_file1)
        assert result1['success'] is True
        assert result1['stats']['success_count'] == 2
        
        # Second import with partial duplicates
        importer2 = CSVImporter()
        result2 = importer2.import_file(csv_file2)
        assert result2['success'] is True
        assert result2['stats']['success_count'] == 2  # 2 new records
        assert result2['stats']['skipped_count'] == 1  # 1 duplicate
        
        # Verify total 4 unique records in database
        with db.get_session() as session:
            spendings = session.query(Spending).all()
            assert len(spendings) == 4
            
    finally:
        os.unlink(csv_file1)
        os.unlink(csv_file2)


def test_duplicate_detection_precision(test_db):
    """Test that duplicate detection is precise - similar but not identical records are imported."""
    csv_content = """Date&Time,Account,Category,Payee/Place,Amount,Cleared,Note
01/01/2023 10:00,Checking,Food,Grocery Store,-50.00,True,Weekly groceries
01/01/2023 10:00,Checking,Food,Grocery Store,-50.01,True,Weekly groceries
01/01/2023 10:01,Checking,Food,Grocery Store,-50.00,True,Weekly groceries
01/01/2023 10:00,Savings,Food,Grocery Store,-50.00,True,Weekly groceries
01/01/2023 10:00,Checking,Food,Different Store,-50.00,True,Weekly groceries
"""
    
    csv_file = create_temp_csv(csv_content)
    
    try:
        importer = CSVImporter()
        result = importer.import_file(csv_file)
        
        # All records should be imported as they differ in at least one key field
        assert result['success'] is True
        assert result['stats']['success_count'] == 5
        assert result['stats']['skipped_count'] == 0
        
        with db.get_session() as session:
            spendings = session.query(Spending).all()
            assert len(spendings) == 5
            
    finally:
        os.unlink(csv_file)