"""Tests for CSV importer tag functionality."""

import pytest
import tempfile
import os
from datetime import datetime
from decimal import Decimal

import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from database import db
from database.models import Spending, Category, Tag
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
def csv_content_with_tags():
    """Sample CSV content with hashtags in notes."""
    return """Date&Time,Account,Category,Payee/Place,Amount,Cleared,Note
01/01/2023 10:00,Checking,Food,Grocery Store,-50.00,True,Weekly groceries #food #weekly
01/02/2023 15:30,Savings,Income,Salary,2000.00,True,Monthly salary #income #work
01/03/2023 09:15,Credit Card,Transport,Gas Station,-35.50,True,Fuel for car #transport #gas #car
01/04/2023 12:00,Checking,Food,Restaurant,-25.00,True,Lunch with friends #food #social #restaurant
01/05/2023 18:30,Checking,Entertainment,Movie Theater,-15.00,True,Movie night #entertainment #social #friday
"""


@pytest.fixture
def csv_content_no_tags():
    """Sample CSV content without hashtags in notes."""
    return """Date&Time,Account,Category,Payee/Place,Amount,Cleared,Note
01/01/2023 10:00,Checking,Food,Grocery Store,-50.00,True,Weekly groceries
01/02/2023 15:30,Savings,Income,Salary,2000.00,True,Monthly salary
01/03/2023 09:15,Credit Card,Transport,Gas Station,-35.50,True,Fuel for car
"""


@pytest.fixture
def csv_content_mixed_tags():
    """Sample CSV content with some entries having tags and some not."""
    return """Date&Time,Account,Category,Payee/Place,Amount,Cleared,Note
01/01/2023 10:00,Checking,Food,Grocery Store,-50.00,True,Weekly groceries #food
01/02/2023 15:30,Savings,Income,Salary,2000.00,True,Monthly salary
01/03/2023 09:15,Credit Card,Transport,Gas Station,-35.50,True,Fuel for car #transport #gas
01/04/2023 12:00,Checking,Food,Restaurant,-25.00,True,Lunch with friends
"""


def create_temp_csv(content: str) -> str:
    """Create temporary CSV file with given content."""
    temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False)
    temp_file.write(content)
    temp_file.close()
    return temp_file.name


class TestCSVImporterTagCreation:
    """Test CSV importer tag creation functionality."""
    
    def test_import_with_tags_auto_create_enabled(self, test_db, csv_content_with_tags):
        """Test import with auto-create tags enabled (default)."""
        csv_file = create_temp_csv(csv_content_with_tags)
        
        try:
            importer = CSVImporter(auto_create_tags=True)
            result = importer.import_file(csv_file)
            
            assert result['success'] is True
            assert result['stats']['success_count'] == 5
            assert result['stats']['tags_created'] > 0
            
            # Verify tags were created in database
            with db.get_session() as session:
                tags = session.query(Tag).all()
                tag_names = {tag.name for tag in tags}
                
                # Expected tags from the CSV content
                expected_tags = {
                    'food', 'weekly', 'income', 'work', 'transport', 
                    'gas', 'car', 'social', 'restaurant', 'entertainment', 'friday'
                }
                assert tag_names == expected_tags
                
                # Verify spendings have associated tags
                spendings = session.query(Spending).all()
                assert len(spendings) == 5
                
                # Check specific spending-tag associations
                grocery_spending = session.query(Spending).filter(
                    Spending.payee == 'Grocery Store'
                ).first()
                grocery_tag_names = {tag.name for tag in grocery_spending.tags}
                assert grocery_tag_names == {'food', 'weekly'}
                
                movie_spending = session.query(Spending).filter(
                    Spending.payee == 'Movie Theater'
                ).first()
                movie_tag_names = {tag.name for tag in movie_spending.tags}
                assert movie_tag_names == {'entertainment', 'social', 'friday'}
                
        finally:
            os.unlink(csv_file)
    
    def test_import_with_tags_auto_create_disabled(self, test_db, csv_content_with_tags):
        """Test import with auto-create tags disabled."""
        csv_file = create_temp_csv(csv_content_with_tags)
        
        try:
            importer = CSVImporter(auto_create_tags=False)
            result = importer.import_file(csv_file)
            
            assert result['success'] is True
            assert result['stats']['success_count'] == 5
            assert result['stats']['tags_created'] == 0
            
            # Verify no tags were created
            with db.get_session() as session:
                tags = session.query(Tag).all()
                assert len(tags) == 0
                
                # Verify spendings have no associated tags
                spendings = session.query(Spending).all()
                for spending in spendings:
                    assert len(spending.tags) == 0
                
        finally:
            os.unlink(csv_file)
    
    def test_import_without_tags_in_notes(self, test_db, csv_content_no_tags):
        """Test import of CSV without hashtags in notes."""
        csv_file = create_temp_csv(csv_content_no_tags)
        
        try:
            importer = CSVImporter(auto_create_tags=True)
            result = importer.import_file(csv_file)
            
            assert result['success'] is True
            assert result['stats']['success_count'] == 3
            assert result['stats']['tags_created'] == 0
            
            # Verify no tags were created
            with db.get_session() as session:
                tags = session.query(Tag).all()
                assert len(tags) == 0
                
        finally:
            os.unlink(csv_file)
    
    def test_import_mixed_content_with_and_without_tags(self, test_db, csv_content_mixed_tags):
        """Test import of CSV with mixed content (some with tags, some without)."""
        csv_file = create_temp_csv(csv_content_mixed_tags)
        
        try:
            importer = CSVImporter(auto_create_tags=True)
            result = importer.import_file(csv_file)
            
            assert result['success'] is True
            assert result['stats']['success_count'] == 4
            assert result['stats']['tags_created'] == 3  # food, transport, gas
            
            # Verify correct tags were created
            with db.get_session() as session:
                tags = session.query(Tag).all()
                tag_names = {tag.name for tag in tags}
                assert tag_names == {'food', 'transport', 'gas'}
                
                # Verify specific associations
                grocery_spending = session.query(Spending).filter(
                    Spending.payee == 'Grocery Store'
                ).first()
                assert {tag.name for tag in grocery_spending.tags} == {'food'}
                
                salary_spending = session.query(Spending).filter(
                    Spending.payee == 'Salary'
                ).first()
                assert len(salary_spending.tags) == 0
                
                gas_spending = session.query(Spending).filter(
                    Spending.payee == 'Gas Station'
                ).first()
                assert {tag.name for tag in gas_spending.tags} == {'transport', 'gas'}
                
                restaurant_spending = session.query(Spending).filter(
                    Spending.payee == 'Restaurant'
                ).first()
                assert len(restaurant_spending.tags) == 0
                
        finally:
            os.unlink(csv_file)


class TestCSVImporterTagReuse:
    """Test CSV importer tag reuse functionality."""
    
    def test_reuse_existing_tags(self, test_db):
        """Test that existing tags are reused instead of creating duplicates."""
        # Create some tags first
        with db.get_session() as session:
            existing_tag = Tag(name='food')
            session.add(existing_tag)
            session.commit()
        
        csv_content = """Date&Time,Account,Category,Payee/Place,Amount,Cleared,Note
01/01/2023 10:00,Checking,Food,Grocery Store,-50.00,True,Weekly groceries #food #new_tag
01/02/2023 15:30,Checking,Food,Restaurant,-25.00,True,Lunch #food #another_new
"""
        
        csv_file = create_temp_csv(csv_content)
        
        try:
            importer = CSVImporter(auto_create_tags=True)
            result = importer.import_file(csv_file)
            
            assert result['success'] is True
            assert result['stats']['success_count'] == 2
            assert result['stats']['tags_created'] == 2  # Only new_tag and another_new
            
            # Verify tag count and reuse
            with db.get_session() as session:
                tags = session.query(Tag).all()
                tag_names = {tag.name for tag in tags}
                assert tag_names == {'food', 'new_tag', 'another_new'}
                assert len(tags) == 3  # 1 existing + 2 new
                
        finally:
            os.unlink(csv_file)
    
    def test_duplicate_tags_in_same_import(self, test_db):
        """Test handling of duplicate tags within the same import."""
        csv_content = """Date&Time,Account,Category,Payee/Place,Amount,Cleared,Note
01/01/2023 10:00,Checking,Food,Grocery Store,-50.00,True,Weekly groceries #food #weekly
01/02/2023 15:30,Checking,Food,Restaurant,-25.00,True,Dinner #food #social
01/03/2023 09:15,Checking,Food,Cafe,-15.00,True,Coffee #food #social #weekly
"""
        
        csv_file = create_temp_csv(csv_content)
        
        try:
            importer = CSVImporter(auto_create_tags=True)
            result = importer.import_file(csv_file)
            
            assert result['success'] is True
            assert result['stats']['success_count'] == 3
            assert result['stats']['tags_created'] == 3  # food, weekly, social
            
            # Verify no duplicate tags were created
            with db.get_session() as session:
                tags = session.query(Tag).all()
                tag_names = {tag.name for tag in tags}
                assert tag_names == {'food', 'weekly', 'social'}
                assert len(tags) == 3
                
        finally:
            os.unlink(csv_file)


class TestCSVImporterTagStatistics:
    """Test CSV importer tag statistics reporting."""
    
    def test_tag_statistics_in_result(self, test_db, csv_content_with_tags):
        """Test that tag statistics are correctly reported in import result."""
        csv_file = create_temp_csv(csv_content_with_tags)
        
        try:
            importer = CSVImporter(auto_create_tags=True)
            result = importer.import_file(csv_file)
            
            assert result['success'] is True
            assert 'tags_created' in result['stats']
            assert 'tags_created' in result['summary']
            assert result['stats']['tags_created'] == result['summary']['tags_created']
            assert result['stats']['tags_created'] > 0
            
        finally:
            os.unlink(csv_file)
    
    def test_tag_statistics_with_auto_create_disabled(self, test_db, csv_content_with_tags):
        """Test tag statistics when auto-create is disabled."""
        csv_file = create_temp_csv(csv_content_with_tags)
        
        try:
            importer = CSVImporter(auto_create_tags=False)
            result = importer.import_file(csv_file)
            
            assert result['success'] is True
            assert result['stats']['tags_created'] == 0
            assert result['summary']['tags_created'] == 0
            
        finally:
            os.unlink(csv_file)


class TestCSVImporterTagValidation:
    """Test CSV importer tag validation."""
    
    def test_invalid_tag_names_are_skipped(self, test_db):
        """Test that invalid tag names are processed correctly during import."""
        csv_content = """Date&Time,Account,Category,Payee/Place,Amount,Cleared,Note
01/01/2023 10:00,Checking,Food,Store,-50.00,True,Note with #valid_tag and #invalid! and #also_valid
"""
        
        csv_file = create_temp_csv(csv_content)
        
        try:
            importer = CSVImporter(auto_create_tags=True)
            result = importer.import_file(csv_file)
            
            assert result['success'] is True
            assert result['stats']['success_count'] == 1
            
            # Verify tags were created - the valid portion of #invalid! becomes 'invalid'
            with db.get_session() as session:
                tags = session.query(Tag).all()
                tag_names = {tag.name for tag in tags}
                assert tag_names == {'valid_tag', 'invalid', 'also_valid'}
                
        finally:
            os.unlink(csv_file)
    
    def test_empty_notes_no_tags_created(self, test_db):
        """Test that empty notes don't cause issues."""
        csv_content = """Date&Time,Account,Category,Payee/Place,Amount,Cleared,Note
01/01/2023 10:00,Checking,Food,Store,-50.00,True,
01/02/2023 15:30,Checking,Food,Store,-25.00,True,Normal note without tags
"""
        
        csv_file = create_temp_csv(csv_content)
        
        try:
            importer = CSVImporter(auto_create_tags=True)
            result = importer.import_file(csv_file)
            
            assert result['success'] is True
            assert result['stats']['success_count'] == 2
            assert result['stats']['tags_created'] == 0
            
            with db.get_session() as session:
                tags = session.query(Tag).all()
                assert len(tags) == 0
                
        finally:
            os.unlink(csv_file)