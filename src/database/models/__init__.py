"""Database models for the spendings application."""

from .spending import Spending
from .category import Category

__all__ = [
    "Spending",
    "Category",
]