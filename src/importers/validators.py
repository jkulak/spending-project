"""Data validation utilities for CSV import."""

from datetime import date, datetime
from decimal import Decimal
from typing import Dict, List, Optional, Any


class ValidationResult:
    """Result of field validation."""
    
    def __init__(self, is_valid: bool, value: Any = None, warnings: List[str] = None):
        self.is_valid = is_valid
        self.value = value
        self.warnings = warnings or []


class SpendingValidator:
    """Validator for spending record data."""
    
    # Required fields that must have values
    REQUIRED_FIELDS = {'amount', 'datetime'}
    
    # Field length limits
    FIELD_LIMITS = {
        'category': 100,
        'account': 100,
        'payee': 200,
    }
    
    # Amount limits (in absolute value)
    MIN_AMOUNT = Decimal('0.01')
    MAX_AMOUNT = Decimal('999999.99')
    
    @classmethod
    def validate_record(cls, record_data: Dict[str, Any], row_number: int) -> ValidationResult:
        """Validate a complete spending record.
        
        Args:
            record_data: Dictionary of field values
            row_number: Row number for logging context
            
        Returns:
            ValidationResult with overall validation status
        """
        warnings = []
        is_valid = True
        
        # Check required fields
        missing_fields = []
        for field in cls.REQUIRED_FIELDS:
            if field not in record_data or record_data[field] is None:
                missing_fields.append(field)
                is_valid = False
        
        if missing_fields:
            pass  # Fields are handled by individual validators
        
        # Validate individual fields
        field_results = {}
        
        # Description field removed
        
        # Validate amount
        if 'amount' in record_data:
            field_results['amount'] = cls._validate_amount(
                record_data['amount'], row_number
            )
        
        # Validate datetime
        if 'datetime' in record_data:
            field_results['datetime'] = cls._validate_datetime(
                record_data['datetime'], row_number
            )
        
        # Validate optional fields
        for field in ['category', 'account', 'payee', 'notes']:
            if field in record_data and record_data[field] is not None:
                field_results[field] = cls._validate_text_field(
                    record_data[field], field, row_number
                )
        
        # Collect warnings from field validations
        for field, result in field_results.items():
            if not result.is_valid:
                is_valid = False
            warnings.extend(result.warnings)
        
        
        return ValidationResult(is_valid, record_data, warnings)
    
    # _validate_description method removed
    
    @classmethod
    def _validate_amount(cls, value: Decimal, row_number: int) -> ValidationResult:
        """Validate amount field."""
        warnings = []
        
        if value is None:
            return ValidationResult(False, value, ["Amount cannot be null"])
        
        # Check if amount is zero
        if value == 0:
            warnings.append("Zero amount detected")
        
        # Check amount limits
        abs_amount = abs(value)
        if abs_amount < cls.MIN_AMOUNT:
            warnings.append(f"Very small amount: {value}")
        
        if abs_amount > cls.MAX_AMOUNT:
            return ValidationResult(False, value, [f"Amount too large: {value}"])
        
        # Log very large amounts as warnings
        if abs_amount > Decimal('10000.00'):
            warnings.append(f"Large amount detected: {value}")
        
        return ValidationResult(True, value, warnings)
    
    @classmethod
    def _validate_datetime(cls, value: datetime, row_number: int) -> ValidationResult:
        """Validate datetime field."""
        warnings = []
        
        if value is None:
            return ValidationResult(False, value, ["Datetime cannot be null"])
        
        # Check if datetime is in the future
        now = datetime.now(value.tzinfo if value.tzinfo else None)
        if value > now:
            warnings.append(f"Future datetime: {value}")
        
        # Check if datetime is very old (more than 10 years ago)
        if (now - value).days > 3650:
            warnings.append(f"Very old datetime: {value}")
        
        return ValidationResult(True, value, warnings)
    
    @classmethod
    def _validate_text_field(cls, value: str, field_name: str, row_number: int) -> ValidationResult:
        """Validate generic text field."""
        warnings = []
        
        if field_name in cls.FIELD_LIMITS:
            max_length = cls.FIELD_LIMITS[field_name]
            if len(value) > max_length:
                warnings.append(f"{field_name} too long ({len(value)} > {max_length})")
        
        # Check for suspicious patterns
        if field_name == 'category' and len(value.strip()) == 0:
            warnings.append("Empty category")
        
        return ValidationResult(True, value, warnings)


class ImportValidator:
    """Validator for entire import operations."""
    
    @classmethod
    def validate_file_structure(cls, file_path: str, expected_headers: List[str]) -> ValidationResult:
        """Validate CSV file structure before import.
        
        Args:
            file_path: Path to CSV file
            expected_headers: Expected column headers
            
        Returns:
            ValidationResult for file structure
        """
        import csv
        import os
        
        warnings = []
        
        # Check file exists
        if not os.path.exists(file_path):
            return ValidationResult(False, None, ["File not found"])
        
        # Check file size
        file_size = os.path.getsize(file_path)
        if file_size == 0:
            return ValidationResult(False, None, ["File is empty"])
        
        if file_size > 50 * 1024 * 1024:  # 50MB
            warnings.append(f"Large file: {file_size / 1024 / 1024:.1f}MB")
        
        # Try to read first few lines
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                # Skip header lines and find data headers
                lines = []
                for i, line in enumerate(f):
                    lines.append(line.strip())
                    if i >= 20:  # Read first 20 lines to find headers
                        break
                
                # Find header line (line with "Date&Time" or similar)
                header_line = None
                header_row_num = None
                for i, line in enumerate(lines):
                    if 'Date&Time' in line or 'Amount' in line:
                        header_line = line
                        header_row_num = i
                        break
                
                if not header_line:
                    return ValidationResult(False, None, ["Could not find header row"])
                
        except UnicodeDecodeError as e:
            return ValidationResult(False, None, ["File encoding error"])
        except Exception as e:
            return ValidationResult(False, None, [f"File read error: {e}"])
        
        if warnings:
            print(f"File validation warnings: {', '.join(warnings)}")
        
        return ValidationResult(True, {"file_size": file_size, "header_row": header_row_num}, warnings)