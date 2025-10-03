"""Validation utilities."""

import re
from typing import Optional


def validate_email(email: str) -> bool:
    """
    Validate an email address.

    Args:
        email: Email address to validate

    Returns:
        True if email is valid, False otherwise

    Example:
        >>> validate_email("user@example.com")
        True
        >>> validate_email("invalid-email")
        False
    """
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def validate_phone(phone: str, country_code: Optional[str] = None) -> bool:
    """
    Validate a phone number.

    Args:
        phone: Phone number to validate
        country_code: Optional country code (e.g., 'US', 'UK')

    Returns:
        True if phone number is valid, False otherwise

    Example:
        >>> validate_phone("555-123-4567")
        True
        >>> validate_phone("+1-555-123-4567", "US")
        True
    """
    # Remove common separators
    cleaned = re.sub(r'[\s\-\(\)]', '', phone)

    # Basic validation - 10-15 digits
    if not re.match(r'^\+?\d{10,15}$', cleaned):
        return False

    return True


def validate_password_strength(password: str, min_length: int = 8) -> tuple[bool, str]:
    """
    Validate password strength.

    Args:
        password: Password to validate
        min_length: Minimum password length

    Returns:
        Tuple of (is_valid, message)

    Example:
        >>> validate_password_strength("Pass123!")
        (True, 'Password is strong')
        >>> validate_password_strength("weak")
        (False, 'Password must be at least 8 characters')
    """
    if len(password) < min_length:
        return False, f"Password must be at least {min_length} characters"

    if not re.search(r'[A-Z]', password):
        return False, "Password must contain at least one uppercase letter"

    if not re.search(r'[a-z]', password):
        return False, "Password must contain at least one lowercase letter"

    if not re.search(r'\d', password):
        return False, "Password must contain at least one digit"

    if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        return False, "Password must contain at least one special character"

    return True, "Password is strong"