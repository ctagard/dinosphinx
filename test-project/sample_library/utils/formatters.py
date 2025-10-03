"""Formatting utilities."""

from decimal import Decimal
from datetime import datetime
from typing import Optional


def format_currency(
    amount: Decimal,
    currency: str = "USD",
    locale: str = "en_US"
) -> str:
    """
    Format a decimal amount as currency.

    Args:
        amount: The amount to format
        currency: Currency code (ISO 4217)
        locale: Locale for formatting

    Returns:
        Formatted currency string

    Example:
        >>> format_currency(Decimal("1234.56"))
        '$1,234.56'
        >>> format_currency(Decimal("1000"), "EUR")
        '€1,000.00'
    """
    # Simple implementation
    currency_symbols = {
        "USD": "$",
        "EUR": "€",
        "GBP": "£",
        "JPY": "¥",
    }

    symbol = currency_symbols.get(currency, currency)

    # Format with thousand separators
    formatted = f"{amount:,.2f}"

    return f"{symbol}{formatted}"


def format_date(
    date: datetime,
    format_string: Optional[str] = None,
    include_time: bool = False
) -> str:
    """
    Format a datetime object.

    Args:
        date: The datetime to format
        format_string: Optional strftime format string
        include_time: Whether to include time in default format

    Returns:
        Formatted date string

    Example:
        >>> from datetime import datetime
        >>> dt = datetime(2024, 1, 15, 14, 30)
        >>> format_date(dt)
        '2024-01-15'
        >>> format_date(dt, include_time=True)
        '2024-01-15 14:30:00'
    """
    if format_string:
        return date.strftime(format_string)

    if include_time:
        return date.strftime("%Y-%m-%d %H:%M:%S")

    return date.strftime("%Y-%m-%d")


def format_file_size(size_bytes: int) -> str:
    """
    Format file size in human-readable format.

    Args:
        size_bytes: Size in bytes

    Returns:
        Formatted size string

    Example:
        >>> format_file_size(1024)
        '1.00 KB'
        >>> format_file_size(1048576)
        '1.00 MB'
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} PB"