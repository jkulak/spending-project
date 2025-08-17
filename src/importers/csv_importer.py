"""Main CSV importer."""

import csv
import time
from typing import Dict, List, Optional, Any, Tuple

from database import db
from database.models import Spending, Category, Tag
from .parsers import CurrencyParser, CurrencyCodeParser, DateParser, TextCleaner, BooleanParser
from .validators import SpendingValidator, ImportValidator
from .tag_extractor import TagExtractor


class CSVImporter:
    """CSV importer for personal expense data."""
    
    # Expected CSV columns mapping
    COLUMN_MAPPING = {
        'Date&Time': 'date',
        'Account': 'account', 
        'Category': 'category',
        'Payee/Place': 'payee',
        'Amount': 'amount',
        'Currency': 'currency',  # Optional currency column
        'Cleared': 'cleared',
        'Note': 'notes'
    }
    
    def __init__(self, auto_create_categories: bool = True, auto_create_tags: bool = True):
        """Initialize CSV importer.
        
        Args:
            auto_create_categories: Whether to auto-create missing categories
            auto_create_tags: Whether to auto-create tags from hashtags in notes
        """
        self.auto_create_categories = auto_create_categories
        self.auto_create_tags = auto_create_tags
        self.stats = {
            'total_rows': 0,
            'processed_rows': 0,
            'success_count': 0,
            'error_count': 0,
            'warning_count': 0,
            'skipped_count': 0,
            'categories_created': 0,
            'tags_created': 0,
            'start_time': None,
            'end_time': None
        }
    
    def import_file(self, file_path: str) -> Dict[str, Any]:
        """Import CSV file with comprehensive logging and error handling.
        
        Args:
            file_path: Path to CSV file to import
            
        Returns:
            Dictionary with import statistics and results
        """
        self.stats['start_time'] = time.time()
        
        try:
            # Validate file structure (Currency column is optional)
            required_columns = [col for col in self.COLUMN_MAPPING.keys() if col != 'Currency']
            file_validation = ImportValidator.validate_file_structure(
                file_path, required_columns
            )
            
            if not file_validation.is_valid:
                return self._create_result(success=False, errors=file_validation.warnings)
            
            # Process the file
            result = self._process_csv_file(file_path)
            
            self.stats['end_time'] = time.time()
            duration = self.stats['end_time'] - self.stats['start_time']
            
            print(f"Import completed: {self.stats['success_count']} success, {self.stats['error_count']} errors, {self.stats['skipped_count']} skipped duplicates, {self.stats['categories_created']} categories created, {self.stats['tags_created']} tags created in {duration:.1f}s")
            
            return result
            
        except Exception as e:
            self.stats['end_time'] = time.time()
            print(f"Import failed: {e}")
            return self._create_result(success=False, errors=[f"Unexpected error: {e}"])
    
    def _process_csv_file(self, file_path: str) -> Dict[str, Any]:
        """Process CSV file row by row."""
        errors = []
        warnings = []
        created_categories = set()
        created_tags = set()
        
        try:
            with open(file_path, 'r', encoding='utf-8') as csvfile:
                # Read all lines to count total and find header
                all_lines = csvfile.readlines()
                
                # Find header row
                header_row_idx = self._find_header_row(all_lines)
                if header_row_idx is None:
                    error_msg = "Could not find header row in CSV"
                    return self._create_result(success=False, errors=[error_msg])
                
                # Calculate data rows
                data_lines = all_lines[header_row_idx + 1:]
                self.stats['total_rows'] = len(data_lines)
                
                # Reset file pointer and skip to header
                csvfile.seek(0)
                for _ in range(header_row_idx):
                    csvfile.readline()
                
                # Process CSV data
                csv_reader = csv.DictReader(csvfile)
                
                with db.get_session() as session:
                    for row_number, row in enumerate(csv_reader, start=1):
                        try:
                            self.stats['processed_rows'] += 1
                            result = self._process_row(row, row_number, session)
                            
                            if result['success']:
                                self.stats['success_count'] += 1
                                
                                # Track created categories
                                if result.get('category_created'):
                                    created_categories.add(result['category_created'])
                                
                                # Track created tags
                                if result.get('tags_created'):
                                    created_tags.update(result['tags_created'])
                            elif result.get('skipped'):
                                self.stats['skipped_count'] += 1
                            else:
                                self.stats['error_count'] += 1
                                errors.append(f"Row {row_number}: {result['error']}")
                            
                            if result.get('warnings'):
                                self.stats['warning_count'] += len(result['warnings'])
                                # Collect warning messages for display
                                for warning in result['warnings']:
                                    warnings.append(f"Row {row_number}: {warning}")
                        
                        except Exception as e:
                            self.stats['error_count'] += 1
                            error_msg = f"Row {row_number}: Unexpected error: {str(e)}"
                            errors.append(error_msg)
                    
                    
        except UnicodeDecodeError as e:
            return self._create_result(success=False, errors=[f"File encoding error: {e}"])
        except Exception as e:
            return self._create_result(success=False, errors=[f"File processing error: {e}"])
        
        self.stats['categories_created'] = len(created_categories)
        self.stats['tags_created'] = len(created_tags)
        
        # Determine overall success
        success = self.stats['error_count'] == 0
        
        return self._create_result(success=success, errors=errors, warnings=warnings)
    
    def _find_header_row(self, lines: List[str]) -> Optional[int]:
        """Find the row containing CSV headers."""
        for i, line in enumerate(lines):
            if 'Date&Time' in line and 'Amount' in line:
                return i
        return None
    
    def _process_row(self, row: Dict[str, str], row_number: int, session) -> Dict[str, Any]:
        """Process a single CSV row."""
        
        try:
            # Parse row data
            parsed_data = self._parse_row_data(row, row_number)
            if not parsed_data:
                return {'success': False, 'error': 'Failed to parse row data'}
            
            # Validate parsed data
            validation = SpendingValidator.validate_record(parsed_data, row_number)
            if not validation.is_valid:
                return {
                    'success': False,
                    'error': 'Validation failed',
                    'warnings': validation.warnings
                }
            
            # Check for duplicates before insertion
            if self._is_duplicate(parsed_data, session):
                return {
                    'success': False,
                    'skipped': True,
                    'warnings': validation.warnings
                }
            
            # Create category if needed
            category_created = None
            if (self.auto_create_categories and parsed_data.get('category') and 
                not self._category_exists(parsed_data['category'], session)):
                
                category_created = self._create_category(parsed_data['category'], session)
            
            # Extract and create tags from notes if needed
            all_tags = []
            newly_created_tag_names = []
            if self.auto_create_tags and parsed_data.get('notes'):
                all_tags, newly_created_tag_names = self._process_tags_from_notes(parsed_data['notes'], session)
            
            # Create spending record
            spending = self._create_spending_record(parsed_data, session)
            
            # Associate tags with spending
            if all_tags:
                self._associate_tags_with_spending(spending, all_tags, session)
            
            result = {
                'success': True,
                'spending_id': spending.id,
                'warnings': validation.warnings
            }
            
            if category_created:
                result['category_created'] = category_created
            
            if newly_created_tag_names:
                result['tags_created'] = newly_created_tag_names
            
            return result
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _parse_row_data(self, row: Dict[str, str], row_number: int) -> Optional[Dict[str, Any]]:
        """Parse raw CSV row data into structured format."""
        parsed = {}
        
        # Parse datetime
        datetime_raw = row.get('Date&Time', '')
        parsed['datetime'] = DateParser.parse_datetime(datetime_raw, row_number)
        if not parsed['datetime']:
            return None
        
        # Parse amount and detect currency
        amount_raw = row.get('Amount', '')
        parsed_amount, detected_currency = CurrencyParser.parse_amount_with_currency(amount_raw, row_number)
        parsed['amount'] = parsed_amount
        if parsed['amount'] is None:
            return None
        
        # Determine if this is income
        parsed['is_income'] = parsed['amount'] > 0
        
        # Parse text fields (description field removed)
        
        parsed['category'] = TextCleaner.clean_text(
            row.get('Category', ''), 'category', 100, row_number
        )
        
        parsed['account'] = TextCleaner.clean_text(
            row.get('Account', ''), 'account', 100, row_number
        )
        
        parsed['payee'] = TextCleaner.clean_text(
            row.get('Payee/Place', ''), 'payee', 200, row_number
        )
        
        parsed['notes'] = TextCleaner.clean_text(
            row.get('Note', ''), 'notes', 1000, row_number
        )
        
        # Parse boolean fields
        parsed['cleared'] = BooleanParser.parse_boolean(
            row.get('Cleared', ''), 'cleared', True, row_number
        )
        
        # Parse currency code - use detected currency from amount or Currency column
        currency_from_column = row.get('Currency', '')
        if currency_from_column:
            # If there's a separate Currency column, use it
            parsed['currency'] = CurrencyCodeParser.parse_currency_code(
                currency_from_column, 'USD', row_number
            )
        elif detected_currency:
            # Use currency detected from amount parsing
            parsed['currency'] = detected_currency
        else:
            # Default to USD if no currency information found
            parsed['currency'] = 'USD'
        
        return parsed
    
    def _is_duplicate(self, data: Dict[str, Any], session) -> bool:
        """Check if a spending record with the same key fields already exists."""
        existing = session.query(Spending).filter(
            Spending.amount == data['amount'],
            Spending.datetime == data['datetime'],
            Spending.account == data.get('account'),
            Spending.payee == data.get('payee')
        ).first()
        
        return existing is not None
    
    def _category_exists(self, category_name: str, session) -> bool:
        """Check if category exists in database."""
        if not category_name:
            return True  # Empty category is allowed
        
        existing = session.query(Category).filter(
            Category.name == category_name
        ).first()
        
        return existing is not None
    
    def _create_category(self, category_name: str, session) -> str:
        """Create new category in database."""
        category = Category(name=category_name)
        session.add(category)
        session.flush()  # Get ID without committing
        
        return category_name
    
    def _create_spending_record(self, data: Dict[str, Any], session) -> Spending:
        """Create spending record in database."""
        spending = Spending(
            amount=data['amount'],
            category=data.get('category'),
            datetime=data['datetime'],
            notes=data.get('notes'),
            currency=data.get('currency', 'USD'),
            account=data.get('account'),
            payee=data.get('payee'),
            is_income=data.get('is_income', False),
            cleared=data.get('cleared', True)
        )
        
        session.add(spending)
        session.flush()  # Get ID without committing
        
        return spending
    
    def _process_tags_from_notes(self, notes: str, session) -> Tuple[List[Tag], List[str]]:
        """Extract tags from notes and create Tag records if needed.
        
        Args:
            notes: Notes text to extract tags from
            session: Database session
            
        Returns:
            Tuple of (all_tags, newly_created_tag_names)
        """
        if not notes:
            return [], []
        
        # Extract tag names from notes
        tag_names = TagExtractor.extract_tags(notes)
        
        if not tag_names:
            return [], []
        
        all_tags = []
        newly_created_tag_names = []
        
        for tag_name in tag_names:
            # Check if tag already exists
            existing_tag = session.query(Tag).filter(Tag.name == tag_name).first()
            
            if existing_tag:
                all_tags.append(existing_tag)
            else:
                # Create new tag
                try:
                    new_tag = Tag(name=tag_name)
                    session.add(new_tag)
                    session.flush()  # Get ID without committing
                    all_tags.append(new_tag)
                    newly_created_tag_names.append(tag_name)
                except ValueError:
                    # Skip invalid tag names
                    continue
        
        return all_tags, newly_created_tag_names
    
    def _associate_tags_with_spending(self, spending: Spending, tags: List[Tag], session) -> None:
        """Associate tags with a spending record.
        
        Args:
            spending: Spending record to associate tags with
            tags: List of Tag objects to associate
            session: Database session
        """
        # Clear existing tags (in case of re-processing)
        spending.tags.clear()
        
        # Add new tags
        for tag in tags:
            spending.tags.append(tag)
        
        session.flush()
    
    def _create_result(self, success: bool, errors: List[str] = None, warnings: List[str] = None) -> Dict[str, Any]:
        """Create standardized result dictionary."""
        return {
            'success': success,
            'stats': self.stats.copy(),
            'errors': errors or [],
            'warnings': warnings or [],
            'summary': {
                'total_processed': self.stats['processed_rows'],
                'successful': self.stats['success_count'],
                'failed': self.stats['error_count'],
                'skipped': self.stats['skipped_count'],
                'warnings': self.stats['warning_count'],
                'categories_created': self.stats['categories_created'],
                'tags_created': self.stats['tags_created'],
                'duration_seconds': (
                    round(self.stats['end_time'] - self.stats['start_time'], 2)
                    if self.stats['end_time'] and self.stats['start_time']
                    else None
                )
            }
        }