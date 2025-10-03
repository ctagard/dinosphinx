"""User model and related utilities."""

from typing import Optional, List
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class User:
    """
    Represents a user in the system.

    This class encapsulates user data and provides methods for
    user management and authentication.

    Args:
        username: The user's unique username
        email: User's email address
        first_name: User's first name
        last_name: User's last name

    Attributes:
        id (int): Unique user identifier
        username (str): The username
        email (str): Email address
        first_name (str): First name
        last_name (str): Last name
        created_at (datetime): Account creation timestamp
        is_active (bool): Whether the account is active
        roles (List[str]): List of user roles

    Example:
        >>> user = User("john_doe", "john@example.com", "John", "Doe")
        >>> user.full_name
        'John Doe'
        >>> user.add_role("admin")
        >>> "admin" in user.roles
        True
    """

    username: str
    email: str
    first_name: str
    last_name: str
    id: Optional[int] = None
    created_at: datetime = field(default_factory=datetime.now)
    is_active: bool = True
    roles: List[str] = field(default_factory=list)

    @property
    def full_name(self) -> str:
        """
        Get the user's full name.

        Returns:
            The full name (first name + last name)
        """
        return f"{self.first_name} {self.last_name}"

    def add_role(self, role: str) -> None:
        """
        Add a role to the user.

        Args:
            role: The role name to add
        """
        if role not in self.roles:
            self.roles.append(role)

    def remove_role(self, role: str) -> bool:
        """
        Remove a role from the user.

        Args:
            role: The role name to remove

        Returns:
            True if role was removed, False if not found
        """
        if role in self.roles:
            self.roles.remove(role)
            return True
        return False

    def has_role(self, role: str) -> bool:
        """
        Check if user has a specific role.

        Args:
            role: The role to check

        Returns:
            True if user has the role, False otherwise
        """
        return role in self.roles

    def deactivate(self) -> None:
        """Deactivate the user account."""
        self.is_active = False

    def activate(self) -> None:
        """Activate the user account."""
        self.is_active = True

    def to_dict(self) -> dict:
        """
        Convert user to dictionary.

        Returns:
            Dictionary representation of the user
        """
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "full_name": self.full_name,
            "created_at": self.created_at.isoformat(),
            "is_active": self.is_active,
            "roles": self.roles,
        }