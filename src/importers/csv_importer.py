"""Main CSV importer with comprehensive logging."""

import csv
import os
import time
from typing import Dict, List, Optional, Any
from decimal import Decimal

import structlog

from database import db
from database.models import Spending, Category
from .parsers import CurrencyParser, DateParser, TextCleaner, BooleanParser
from .validators import SpendingValidator, ImportValidator

logger = structlog.get_logger(__name__)


class CSVImporter:
    """CSV importer for personal expense data with extensive logging."""
    
    # Expected CSV columns mapping
    COLUMN_MAPPING = {
        'Date&Time': 'date',
        'Account': 'account', 
        'Category': 'category',
        'Payee/Place': 'payee',
        'Amount': 'amount',
        'Cleared': 'cleared',
        'Note': 'notes'
    }
    
    def __init__(self, auto_create_categories: bool = True, progress_interval: int = 100):
        """Initialize CSV importer.
        
        Args:
            auto_create_categories: Whether to auto-create missing categories
            progress_interval: How often to log progress (every N rows)
        """
        self.auto_create_categories = auto_create_categories
        self.progress_interval = progress_interval
        self.stats = {
            'total_rows': 0,
            'processed_rows': 0,
            'success_count': 0,
            'error_count': 0,
            'warning_count': 0,
            'categories_created': 0,
            'start_time': None,
            'end_time': None
        }
        
        logger.info(
            "importer_initialized",
            auto_create_categories=auto_create_categories,
            progress_interval=progress_interval
        )
    
    def import_file(self, file_path: str) -> Dict[str, Any]:
        """Import CSV file with comprehensive logging and error handling.
        
        Args:
            file_path: Path to CSV file to import
            
        Returns:
            Dictionary with import statistics and results
        """
        logger.info("import_started", file_path=file_path)
        self.stats['start_time'] = time.time()
        
        try:
            # Validate file structure
            file_validation = ImportValidator.validate_file_structure(
                file_path, list(self.COLUMN_MAPPING.keys())
            )
            
            if not file_validation.is_valid:
                logger.critical(
                    "file_validation_failed",
                    file_path=file_path,
                    errors=file_validation.warnings
                )
                return self._create_result(success=False, errors=file_validation.warnings)
            
            # Process the file
            result = self._process_csv_file(file_path)
            
            self.stats['end_time'] = time.time()
            duration = self.stats['end_time'] - self.stats['start_time']
            
            logger.info(
                "import_completed",
                file_path=file_path,
                duration_seconds=round(duration, 2),
                **self.stats
            )
            
            return result
            
        except Exception as e:
            self.stats['end_time'] = time.time()
            logger.critical(
                "import_failed_unexpectedly",
                file_path=file_path,
                error=str(e),
                error_type=type(e).__name__
            )
            return self._create_result(success=False, errors=[f"Unexpected error: {e}"])
    
    def _process_csv_file(self, file_path: str) -> Dict[str, Any]:
        """Process CSV file row by row."""
        errors = []
        created_categories = set()
        
        try:
            with open(file_path, 'r', encoding='utf-8') as csvfile:
                # Read all lines to count total and find header
                all_lines = csvfile.readlines()
                
                # Find header row
                header_row_idx = self._find_header_row(all_lines)
                if header_row_idx is None:
                    error_msg = "Could not find header row in CSV"
                    logger.error("header_not_found", file_path=file_path)
                    return self._create_result(success=False, errors=[error_msg])
                
                # Calculate data rows
                data_lines = all_lines[header_row_idx + 1:]
                self.stats['total_rows'] = len(data_lines)
                
                logger.info(
                    "csv_structure_analyzed",
                    file_path=file_path,
                    header_row=header_row_idx,
                    total_data_rows=self.stats['total_rows']
                )
                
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
                            else:
                                self.stats['error_count'] += 1
                                errors.append(f"Row {row_number}: {result['error']}")
                            
                            if result.get('warnings'):
                                self.stats['warning_count'] += len(result['warnings'])
                            
                            # Log progress
                            if row_number % self.progress_interval == 0:
                                self._log_progress(row_number)
                        
                        except Exception as e:
                            self.stats['error_count'] += 1
                            error_msg = f"Row {row_number}: Unexpected error: {str(e)}"
                            errors.append(error_msg)
                            logger.error(
                                "row_processing_failed",
                                row_number=row_number,
                                error=str(e),
                                error_type=type(e).__name__
                            )
                    
                    # Final progress log
                    self._log_progress(self.stats['processed_rows'], final=True)
                    
        except UnicodeDecodeError as e:
            logger.error("file_encoding_error", file_path=file_path, error=str(e))
            return self._create_result(success=False, errors=[f"File encoding error: {e}"])
        except Exception as e:
            logger.error("file_processing_error", file_path=file_path, error=str(e))
            return self._create_result(success=False, errors=[f"File processing error: {e}"])
        
        self.stats['categories_created'] = len(created_categories)
        
        # Determine overall success
        success = self.stats['error_count'] == 0
        if not success and self.stats['success_count'] > 0:
            logger.warning(
                "partial_import_success",
                success_count=self.stats['success_count'],
                error_count=self.stats['error_count']
            )
        
        return self._create_result(success=success, errors=errors)
    
    def _find_header_row(self, lines: List[str]) -> Optional[int]:
        """Find the row containing CSV headers."""
        for i, line in enumerate(lines):
            if 'Date&Time' in line and 'Amount' in line:
                logger.debug("header_row_found", row_index=i, header_content=line.strip())
                return i
        return None
    
    def _process_row(self, row: Dict[str, str], row_number: int, session) -> Dict[str, Any]:
        """Process a single CSV row."""
        logger.debug("processing_row", row_number=row_number, raw_data=dict(row))
        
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
            
            # Create category if needed
            category_created = None
            if (self.auto_create_categories and parsed_data.get('category') and 
                not self._category_exists(parsed_data['category'], session)):
                
                category_created = self._create_category(parsed_data['category'], session)
            
            # Create spending record
            spending = self._create_spending_record(parsed_data, session)
            
            logger.debug(
                "row_processed_successfully",
                row_number=row_number,
                spending_id=spending.id,
                amount=str(spending.amount),
                category=spending.category
            )
            
            result = {
                'success': True,
                'spending_id': spending.id,
                'warnings': validation.warnings
            }
            
            if category_created:
                result['category_created'] = category_created
            
            return result
            
        except Exception as e:
            logger.error(
                "row_processing_error",
                row_number=row_number,
                error=str(e),
                error_type=type(e).__name__
            )
            return {'success': False, 'error': str(e)}
    
    def _parse_row_data(self, row: Dict[str, str], row_number: int) -> Optional[Dict[str, Any]]:
        """Parse raw CSV row data into structured format."""
        parsed = {}
        
        # Parse date
        date_raw = row.get('Date&Time', '')
        parsed['date'] = DateParser.parse_date(date_raw, row_number)
        if not parsed['date']:
            logger.error("date_parsing_failed", row_number=row_number, raw_date=date_raw)
            return None
        
        # Parse amount
        amount_raw = row.get('Amount', '')
        parsed['amount'] = CurrencyParser.parse_amount(amount_raw, row_number)
        if parsed['amount'] is None:
            logger.error("amount_parsing_failed", row_number=row_number, raw_amount=amount_raw)
            return None
        
        # Determine if this is income
        parsed['is_income'] = parsed['amount'] > 0
        
        # Parse text fields
        parsed['description'] = TextCleaner.clean_text(
            row.get('Payee/Place', ''), 'description', 255, row_number
        )
        
        # If description is empty, try to use category or account
        if not parsed['description']:
            parsed['description'] = (
                row.get('Category', '') or 
                row.get('Account', '') or 
                'Imported expense'
            )[:255]
        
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
            row.get('Note', ''), 'notes', None, row_number
        )
        
        # Parse boolean fields
        parsed['cleared'] = BooleanParser.parse_boolean(
            row.get('Cleared', ''), 'cleared', True, row_number
        )
        
        return parsed
    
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
        
        logger.info(
            "category_created",
            category_name=category_name,
            category_id=category.id,
            auto_created=True
        )
        
        return category_name
    
    def _create_spending_record(self, data: Dict[str, Any], session) -> Spending:
        """Create spending record in database."""
        spending = Spending(
            description=data['description'],
            amount=data['amount'],
            category=data.get('category'),
            date=data['date'],
            notes=data.get('notes'),
            account=data.get('account'),
            payee=data.get('payee'),
            is_income=data.get('is_income', False),
            cleared=data.get('cleared', True)
        )
        
        session.add(spending)
        session.flush()  # Get ID without committing
        
        return spending
    
    def _log_progress(self, current_row: int, final: bool = False) -> None:
        """Log import progress."""
        if self.stats['total_rows'] > 0:
            percentage = (current_row / self.stats['total_rows']) * 100
        else:
            percentage = 0
        
        logger.info(
            "import_progress" if not final else "import_progress_final",
            current_row=current_row,
            total_rows=self.stats['total_rows'],
            percentage=round(percentage, 1),
            success_count=self.stats['success_count'],
            error_count=self.stats['error_count'],
            warning_count=self.stats['warning_count']
        )
    
    def _create_result(self, success: bool, errors: List[str] = None) -> Dict[str, Any]:
        """Create standardized result dictionary."""
        return {
            'success': success,
            'stats': self.stats.copy(),
            'errors': errors or [],
            'summary': {
                'total_processed': self.stats['processed_rows'],
                'successful': self.stats['success_count'],
                'failed': self.stats['error_count'],
                'warnings': self.stats['warning_count'],
                'categories_created': self.stats['categories_created'],
                'duration_seconds': (
                    round(self.stats['end_time'] - self.stats['start_time'], 2)
                    if self.stats['end_time'] and self.stats['start_time']
                    else None
                )
            }
        }