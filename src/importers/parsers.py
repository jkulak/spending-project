"""Parsing utilities for CSV import with comprehensive logging."""

import re
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
from typing import Optional, Tuple

import structlog

logger = structlog.get_logger(__name__)


class CurrencyParser:
    """Parser for Polish currency format with extensive logging."""
    
    # Pattern to match Polish currency: "zł123.45", "-zł123.45", "123.45", etc.
    CURRENCY_PATTERN = re.compile(r'^([+-]?)(?:zł)?([0-9\s,]+\.?[0-9]*)$')
    
    @classmethod
    def parse_amount(cls, raw_value: str, row_number: int = None) -> Optional[Decimal]:
        """Parse currency string to Decimal with debug logging.
        
        Args:
            raw_value: Raw currency string from CSV
            row_number: Optional row number for logging context
            
        Returns:
            Parsed Decimal amount or None if parsing fails
        """
        if not raw_value or raw_value.strip() == '':
            logger.debug(
                "empty_amount_field",
                row_number=row_number,
                raw_value=raw_value,
                result=None
            )
            return None
            
        # Clean the input
        cleaned = raw_value.strip()
        
        # Handle null values
        if cleaned.lower() in ('(null)', 'null', 'n/a'):
            logger.warning(
                "null_amount_value",
                row_number=row_number,
                raw_value=raw_value,
                defaulted_to=Decimal('0.00')
            )
            return Decimal('0.00')
        
        # Try to match currency pattern
        match = cls.CURRENCY_PATTERN.match(cleaned)
        if not match:
            logger.error(
                "currency_parse_failed",
                row_number=row_number,
                raw_value=raw_value,
                pattern_matched=False
            )
            return None
            
        sign, number_part = match.groups()
        
        # Clean the number part
        number_clean = re.sub(r'[\s,]', '', number_part)
        
        try:
            amount = Decimal(number_clean)
            
            # Apply negative sign if present
            if sign == '-':
                amount = -amount
                
            logger.debug(
                "currency_parsed",
                row_number=row_number,
                raw_value=raw_value,
                parsed_amount=str(amount),
                is_negative=amount < 0
            )
            
            return amount
            
        except (InvalidOperation, ValueError) as e:
            logger.error(
                "decimal_conversion_failed",
                row_number=row_number,
                raw_value=raw_value,
                number_part=number_clean,
                error=str(e)
            )
            return None


class DateParser:
    """Parser for date formats with extensive logging."""
    
    # Common date formats in the CSV
    DATE_FORMATS = [
        '%m/%d/%Y %H:%M %p',  # "02/16/2021 00:56 PM" (24h format with AM/PM)
        '%m/%d/%Y %I:%M %p',  # "02/16/2021 12:56 PM" (12h format with AM/PM)
        '%m/%d/%Y %H:%M',     # "02/16/2021 13:56"
        '%m/%d/%Y',           # "02/16/2021"
        '%Y-%m-%d',           # "2021-02-16"
        '%d/%m/%Y',           # "16/02/2021"
    ]
    
    @classmethod
    def parse_date(cls, raw_value: str, row_number: int = None) -> Optional[date]:
        """Parse date string to date object with debug logging.
        
        Args:
            raw_value: Raw date string from CSV
            row_number: Optional row number for logging context
            
        Returns:
            Parsed date object or None if parsing fails
        """
        if not raw_value or raw_value.strip() == '':
            logger.debug(
                "empty_date_field",
                row_number=row_number,
                raw_value=raw_value,
                result=None
            )
            return None
            
        cleaned = raw_value.strip()
        
        # Handle null values
        if cleaned.lower() in ('(null)', 'null', 'n/a'):
            logger.warning(
                "null_date_value",
                row_number=row_number,
                raw_value=raw_value,
                defaulted_to="today"
            )
            return date.today()
        
        # Try each date format
        for date_format in cls.DATE_FORMATS:
            try:
                parsed_datetime = datetime.strptime(cleaned, date_format)
                parsed_date = parsed_datetime.date()
                
                logger.debug(
                    "date_parsed",
                    row_number=row_number,
                    raw_value=raw_value,
                    format_used=date_format,
                    parsed_date=parsed_date.isoformat()
                )
                
                return parsed_date
                
            except ValueError:
                continue
        
        # If no format worked, log error
        logger.error(
            "date_parse_failed",
            row_number=row_number,
            raw_value=raw_value,
            tried_formats=cls.DATE_FORMATS
        )
        return None


class TextCleaner:
    """Text cleaning utilities with logging."""
    
    @classmethod
    def clean_text(cls, raw_value: str, field_name: str, max_length: int = None, 
                   row_number: int = None) -> str:
        """Clean and validate text field with logging.
        
        Args:
            raw_value: Raw text from CSV
            field_name: Name of the field being cleaned
            max_length: Maximum allowed length
            row_number: Optional row number for logging context
            
        Returns:
            Cleaned text string
        """
        if not raw_value:
            logger.debug(
                "empty_text_field",
                row_number=row_number,
                field_name=field_name,
                result=""
            )
            return ""
        
        # Handle null values
        if raw_value.strip().lower() in ('(null)', 'null', 'n/a'):
            logger.debug(
                "null_text_value",
                row_number=row_number,
                field_name=field_name,
                raw_value=raw_value,
                result=""
            )
            return ""
        
        # Clean the text
        cleaned = raw_value.strip()
        
        # Remove extra whitespace and normalize
        cleaned = re.sub(r'\s+', ' ', cleaned)
        
        # Truncate if too long
        if max_length and len(cleaned) > max_length:
            original_length = len(cleaned)
            cleaned = cleaned[:max_length].rstrip()
            
            logger.warning(
                "text_truncated",
                row_number=row_number,
                field_name=field_name,
                original_length=original_length,
                max_length=max_length,
                truncated_text=cleaned[-50:] if len(cleaned) > 50 else cleaned
            )
        
        logger.debug(
            "text_cleaned",
            row_number=row_number,
            field_name=field_name,
            original_length=len(raw_value),
            cleaned_length=len(cleaned)
        )
        
        return cleaned


class BooleanParser:
    """Parser for boolean values with logging."""
    
    TRUE_VALUES = {'yes', 'true', '1', 'y', 't', 'on', 'enabled'}
    FALSE_VALUES = {'no', 'false', '0', 'n', 'f', 'off', 'disabled'}
    
    @classmethod
    def parse_boolean(cls, raw_value: str, field_name: str, default: bool = False,
                     row_number: int = None) -> bool:
        """Parse boolean value with logging.
        
        Args:
            raw_value: Raw boolean string from CSV
            field_name: Name of the field being parsed
            default: Default value if parsing fails
            row_number: Optional row number for logging context
            
        Returns:
            Parsed boolean value
        """
        if not raw_value or raw_value.strip() == '':
            logger.debug(
                "empty_boolean_field",
                row_number=row_number,
                field_name=field_name,
                defaulted_to=default
            )
            return default
        
        cleaned = raw_value.strip().lower()
        
        if cleaned in cls.TRUE_VALUES:
            result = True
        elif cleaned in cls.FALSE_VALUES:
            result = False
        else:
            logger.warning(
                "boolean_parse_unclear",
                row_number=row_number,
                field_name=field_name,
                raw_value=raw_value,
                defaulted_to=default
            )
            result = default
        
        logger.debug(
            "boolean_parsed",
            row_number=row_number,
            field_name=field_name,
            raw_value=raw_value,
            parsed_value=result
        )
        
        return result