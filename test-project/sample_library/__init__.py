"""
Sample Library - A demonstration package for testing dinosphinx.

This library provides utilities for data processing, model management,
and core functionality commonly found in production Python applications.
"""

__version__ = "1.0.0"
__author__ = "Sample Library Team"

from .core import DataProcessor, Pipeline
from .models import User, Product, Order
from .utils import validate_email, format_currency

__all__ = [
    "DataProcessor",
    "Pipeline",
    "User",
    "Product",
    "Order",
    "validate_email",
    "format_currency",
]