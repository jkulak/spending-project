"""Data validation utilities for CSV import with warning logs."""

from datetime import date
from decimal import Decimal
from typing import Dict, List, Optional, Any

import structlog

logger = structlog.get_logger(__name__)


class ValidationResult:
    """Result of field validation with logging context."""
    
    def __init__(self, is_valid: bool, value: Any = None, warnings: List[str] = None):
        self.is_valid = is_valid
        self.value = value
        self.warnings = warnings or []


class SpendingValidator:
    """Validator for spending record data with comprehensive logging."""
    
    # Required fields that must have values
    REQUIRED_FIELDS = {'description', 'amount', 'date'}
    
    # Field length limits
    FIELD_LIMITS = {
        'description': 255,
        'category': 100,
        'account': 100,
        'payee': 200,
    }
    
    # Amount limits (in absolute value)
    MIN_AMOUNT = Decimal('0.01')
    MAX_AMOUNT = Decimal('999999.99')
    
    @classmethod
    def validate_record(cls, record_data: Dict[str, Any], row_number: int) -> ValidationResult:
        """Validate a complete spending record with logging.
        
        Args:
            record_data: Dictionary of field values
            row_number: Row number for logging context
            
        Returns:
            ValidationResult with overall validation status
        """
        warnings = []
        is_valid = True
        
        logger.debug(
            "validation_started",
            row_number=row_number,
            fields_to_validate=list(record_data.keys())
        )
        
        # Check required fields
        missing_fields = []
        for field in cls.REQUIRED_FIELDS:
            if field not in record_data or record_data[field] is None:
                missing_fields.append(field)
                is_valid = False
        
        if missing_fields:
            logger.error(
                "required_fields_missing",
                row_number=row_number,
                missing_fields=missing_fields,
                available_fields=list(record_data.keys())
            )
        
        # Validate individual fields
        field_results = {}
        
        # Validate description
        if 'description' in record_data:
            field_results['description'] = cls._validate_description(
                record_data['description'], row_number
            )
        
        # Validate amount
        if 'amount' in record_data:
            field_results['amount'] = cls._validate_amount(
                record_data['amount'], row_number
            )
        
        # Validate date
        if 'date' in record_data:
            field_results['date'] = cls._validate_date(
                record_data['date'], row_number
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
        
        # Log validation summary
        if is_valid:
            logger.info(
                "record_validation_passed",
                row_number=row_number,
                warnings_count=len(warnings)
            )
        else:
            logger.warning(
                "record_validation_failed",
                row_number=row_number,
                failed_fields=[f for f, r in field_results.items() if not r.is_valid],
                warnings_count=len(warnings)
            )
        
        return ValidationResult(is_valid, record_data, warnings)
    
    @classmethod
    def _validate_description(cls, value: str, row_number: int) -> ValidationResult:
        """Validate description field."""
        warnings = []
        
        if not value or not value.strip():
            logger.warning(
                "empty_description",
                row_number=row_number,
                value=value
            )
            return ValidationResult(False, value, ["Description cannot be empty"])
        
        if len(value) > cls.FIELD_LIMITS['description']:
            warnings.append(f"Description too long ({len(value)} > {cls.FIELD_LIMITS['description']})")
            logger.warning(
                "description_too_long",
                row_number=row_number,
                length=len(value),
                max_length=cls.FIELD_LIMITS['description']
            )
        
        return ValidationResult(True, value, warnings)
    
    @classmethod
    def _validate_amount(cls, value: Decimal, row_number: int) -> ValidationResult:
        """Validate amount field."""
        warnings = []
        
        if value is None:
            logger.warning(
                "null_amount",
                row_number=row_number
            )
            return ValidationResult(False, value, ["Amount cannot be null"])
        
        # Check if amount is zero
        if value == 0:
            warnings.append("Zero amount detected")
            logger.warning(
                "zero_amount",
                row_number=row_number,
                value=str(value)
            )
        
        # Check amount limits
        abs_amount = abs(value)
        if abs_amount < cls.MIN_AMOUNT:
            warnings.append(f"Very small amount: {value}")
            logger.warning(
                "very_small_amount",
                row_number=row_number,
                value=str(value),
                min_amount=str(cls.MIN_AMOUNT)
            )
        
        if abs_amount > cls.MAX_AMOUNT:
            logger.error(
                "amount_too_large",
                row_number=row_number,
                value=str(value),
                max_amount=str(cls.MAX_AMOUNT)
            )
            return ValidationResult(False, value, [f"Amount too large: {value}"])
        
        # Log very large amounts as warnings
        if abs_amount > Decimal('10000.00'):
            warnings.append(f"Large amount detected: {value}")
            logger.warning(
                "large_amount_detected",
                row_number=row_number,
                value=str(value)
            )
        
        return ValidationResult(True, value, warnings)
    
    @classmethod
    def _validate_date(cls, value: date, row_number: int) -> ValidationResult:
        """Validate date field."""
        warnings = []
        
        if value is None:
            logger.warning(
                "null_date",
                row_number=row_number
            )
            return ValidationResult(False, value, ["Date cannot be null"])
        
        # Check if date is in the future
        today = date.today()
        if value > today:
            warnings.append(f"Future date: {value}")
            logger.warning(
                "future_date",
                row_number=row_number,
                date=value.isoformat(),
                today=today.isoformat()
            )
        
        # Check if date is very old (more than 10 years ago)
        if (today - value).days > 3650:
            warnings.append(f"Very old date: {value}")
            logger.warning(
                "very_old_date",
                row_number=row_number,
                date=value.isoformat(),
                days_ago=(today - value).days
            )
        
        return ValidationResult(True, value, warnings)
    
    @classmethod
    def _validate_text_field(cls, value: str, field_name: str, row_number: int) -> ValidationResult:
        """Validate generic text field."""
        warnings = []
        
        if field_name in cls.FIELD_LIMITS:
            max_length = cls.FIELD_LIMITS[field_name]
            if len(value) > max_length:
                warnings.append(f"{field_name} too long ({len(value)} > {max_length})")
                logger.warning(
                    "text_field_too_long",
                    row_number=row_number,
                    field_name=field_name,
                    length=len(value),
                    max_length=max_length
                )
        
        # Check for suspicious patterns
        if field_name == 'category' and len(value.strip()) == 0:
            warnings.append("Empty category")
            logger.warning(
                "empty_category",
                row_number=row_number,
                value=value
            )
        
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
            logger.error("file_not_found", file_path=file_path)
            return ValidationResult(False, None, ["File not found"])
        
        # Check file size
        file_size = os.path.getsize(file_path)
        if file_size == 0:
            logger.error("empty_file", file_path=file_path)
            return ValidationResult(False, None, ["File is empty"])
        
        if file_size > 50 * 1024 * 1024:  # 50MB
            warnings.append(f"Large file: {file_size / 1024 / 1024:.1f}MB")
            logger.warning("large_file_detected", file_path=file_path, size_mb=file_size / 1024 / 1024)
        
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
                    logger.error("no_header_found", file_path=file_path, first_lines=lines[:5])
                    return ValidationResult(False, None, ["Could not find header row"])
                
                logger.info(
                    "header_found",
                    file_path=file_path,
                    header_row=header_row_num,
                    header_line=header_line
                )
                
        except UnicodeDecodeError as e:
            logger.error("encoding_error", file_path=file_path, error=str(e))
            return ValidationResult(False, None, ["File encoding error"])
        except Exception as e:
            logger.error("file_read_error", file_path=file_path, error=str(e))
            return ValidationResult(False, None, [f"File read error: {e}"])
        
        logger.info(
            "file_structure_valid",
            file_path=file_path,
            file_size_mb=file_size / 1024 / 1024,
            warnings_count=len(warnings)
        )
        
        return ValidationResult(True, {"file_size": file_size, "header_row": header_row_num}, warnings)