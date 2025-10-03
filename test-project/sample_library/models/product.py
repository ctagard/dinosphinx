"""Product model and inventory management."""

from typing import Optional, Dict, Any
from dataclasses import dataclass, field
from decimal import Decimal


@dataclass
class Product:
    """
    Represents a product in the inventory.

    Args:
        name: Product name
        sku: Stock Keeping Unit (unique identifier)
        price: Product price

    Attributes:
        name (str): The product name
        sku (str): Unique SKU
        price (Decimal): Product price
        description (str): Product description
        category (str): Product category
        stock_quantity (int): Available quantity
        metadata (dict): Additional product metadata
    """

    name: str
    sku: str
    price: Decimal
    description: str = ""
    category: str = "general"
    stock_quantity: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)

    def is_in_stock(self) -> bool:
        """
        Check if product is in stock.

        Returns:
            True if stock quantity is greater than 0
        """
        return self.stock_quantity > 0

    def add_stock(self, quantity: int) -> None:
        """
        Add stock to inventory.

        Args:
            quantity: Number of items to add

        Raises:
            ValueError: If quantity is negative
        """
        if quantity < 0:
            raise ValueError("Quantity must be positive")
        self.stock_quantity += quantity

    def remove_stock(self, quantity: int) -> bool:
        """
        Remove stock from inventory.

        Args:
            quantity: Number of items to remove

        Returns:
            True if stock was removed, False if insufficient stock

        Raises:
            ValueError: If quantity is negative
        """
        if quantity < 0:
            raise ValueError("Quantity must be positive")

        if self.stock_quantity >= quantity:
            self.stock_quantity -= quantity
            return True
        return False

    def calculate_total(self, quantity: int) -> Decimal:
        """
        Calculate total price for a quantity.

        Args:
            quantity: Number of items

        Returns:
            Total price as Decimal
        """
        return self.price * Decimal(quantity)

    def apply_discount(self, percentage: float) -> Decimal:
        """
        Apply a discount to the price.

        Args:
            percentage: Discount percentage (0-100)

        Returns:
            Discounted price

        Raises:
            ValueError: If percentage is not between 0 and 100
        """
        if not 0 <= percentage <= 100:
            raise ValueError("Percentage must be between 0 and 100")

        discount_multiplier = Decimal(1 - (percentage / 100))
        return self.price * discount_multiplier