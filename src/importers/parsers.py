"""Parsing utilities for CSV import."""

import re
from datetime import datetime, date, UTC
from decimal import Decimal, InvalidOperation
from typing import Optional, Tuple


class CurrencyParser:
    """Parser for Polish currency format."""
    
    # Pattern to match Polish currency: "zł123.45", "-zł123.45", "123.45", etc.
    CURRENCY_PATTERN = re.compile(r'^([+-]?)(?:zł)?([0-9\s,]+\.?[0-9]*)$')
    
    @classmethod
    def parse_amount(cls, raw_value: str, row_number: int = None) -> Optional[Decimal]:
        """Parse currency string to Decimal.
        
        Args:
            raw_value: Raw currency string from CSV
            row_number: Optional row number for logging context
            
        Returns:
            Parsed Decimal amount or None if parsing fails
        """
        if not raw_value or raw_value.strip() == '':
            return None
            
        # Clean the input
        cleaned = raw_value.strip()
        
        # Handle null values
        if cleaned.lower() in ('(null)', 'null', 'n/a'):
            return Decimal('0.00')
        
        # Try to match currency pattern
        match = cls.CURRENCY_PATTERN.match(cleaned)
        if not match:
            return None
            
        sign, number_part = match.groups()
        
        # Clean the number part
        number_clean = re.sub(r'[\s,]', '', number_part)
        
        try:
            amount = Decimal(number_clean)
            
            # Apply negative sign if present
            if sign == '-':
                amount = -amount
            
            return amount
            
        except (InvalidOperation, ValueError):
            return None


class DateParser:
    """Parser for date formats."""
    
    # Common date formats in the CSV
    DATE_FORMATS = [
        '%m/%d/%Y %I:%M %p',  # "02/16/2021 12:56 PM" (12h format with AM/PM)
        '%m/%d/%Y %H:%M',     # "02/16/2021 13:56" (24h format without AM/PM)
        '%m/%d/%Y',           # "02/16/2021"
        '%Y-%m-%d',           # "2021-02-16"
        '%d/%m/%Y',           # "16/02/2021"
    ]
    
    @classmethod
    def parse_datetime(cls, raw_value: str, row_number: int = None) -> Optional[datetime]:
        """Parse date string to datetime object.
        
        Args:
            raw_value: Raw date string from CSV
            row_number: Optional row number for logging context
            
        Returns:
            Parsed datetime object or None if parsing fails
        """
        if not raw_value or raw_value.strip() == '':
            return None
            
        cleaned = raw_value.strip()
        
        # Handle null values
        if cleaned.lower() in ('(null)', 'null', 'n/a'):
            return datetime.now(UTC)
        
        # Fix malformed 12-hour times (00:XX PM/AM should be 12:XX PM/AM)
        if ' 00:' in cleaned and (' PM' in cleaned or ' AM' in cleaned):
            cleaned = cleaned.replace(' 00:', ' 12:')
        
        # Try each date format
        for date_format in cls.DATE_FORMATS:
            try:
                parsed_datetime = datetime.strptime(cleaned, date_format)
                # Convert to UTC timezone
                return parsed_datetime.replace(tzinfo=UTC)
            except ValueError:
                continue
        
        return None


class TextCleaner:
    """Text cleaning utilities."""
    
    @classmethod
    def clean_text(cls, raw_value: str, field_name: str, max_length: int = None, 
                   row_number: int = None) -> str:
        """Clean and validate text field.
        
        Args:
            raw_value: Raw text from CSV
            field_name: Name of the field being cleaned
            max_length: Maximum allowed length
            row_number: Optional row number for logging context
            
        Returns:
            Cleaned text string
        """
        if not raw_value:
            return ""
        
        # Handle null values
        if raw_value.strip().lower() in ('(null)', 'null', 'n/a'):
            return ""
        
        # Clean the text
        cleaned = raw_value.strip()
        
        # Remove extra whitespace and normalize
        cleaned = re.sub(r'\s+', ' ', cleaned)
        
        # Truncate if too long
        if max_length and len(cleaned) > max_length:
            cleaned = cleaned[:max_length].rstrip()
        
        return cleaned


class BooleanParser:
    """Parser for boolean values."""
    
    TRUE_VALUES = {'yes', 'true', '1', 'y', 't', 'on', 'enabled'}
    FALSE_VALUES = {'no', 'false', '0', 'n', 'f', 'off', 'disabled'}
    
    @classmethod
    def parse_boolean(cls, raw_value: str, field_name: str, default: bool = False,
                     row_number: int = None) -> bool:
        """Parse boolean value.
        
        Args:
            raw_value: Raw boolean string from CSV
            field_name: Name of the field being parsed
            default: Default value if parsing fails
            row_number: Optional row number for logging context
            
        Returns:
            Parsed boolean value
        """
        if not raw_value or raw_value.strip() == '':
            return default
        
        cleaned = raw_value.strip().lower()
        
        if cleaned in cls.TRUE_VALUES:
            return True
        elif cleaned in cls.FALSE_VALUES:
            return False
        else:
            return default