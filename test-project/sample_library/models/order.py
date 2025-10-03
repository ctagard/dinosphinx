"""Order model and order processing."""

from typing import List, Optional
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum

from .user import User
from .product import Product


class OrderStatus(Enum):
    """Order status enumeration."""

    PENDING = "pending"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


@dataclass
class OrderItem:
    """
    Represents an item in an order.

    Attributes:
        product (Product): The product
        quantity (int): Quantity ordered
        price_at_purchase (Decimal): Price when ordered
    """

    product: Product
    quantity: int
    price_at_purchase: Decimal

    def get_total(self) -> Decimal:
        """
        Calculate total for this order item.

        Returns:
            Total price for the quantity
        """
        return self.price_at_purchase * Decimal(self.quantity)


@dataclass
class Order:
    """
    Represents a customer order.

    This class manages order lifecycle, items, and calculations.

    Args:
        user: The user placing the order
        order_number: Unique order number

    Attributes:
        user (User): The customer
        order_number (str): Unique identifier
        items (List[OrderItem]): Order items
        status (OrderStatus): Current order status
        created_at (datetime): Order creation time
        updated_at (datetime): Last update time

    Example:
        >>> user = User("john", "john@example.com", "John", "Doe")
        >>> order = Order(user, "ORD-001")
        >>> product = Product("Widget", "WDG-001", Decimal("19.99"))
        >>> order.add_item(product, 2)
        >>> order.get_total()
        Decimal('39.98')
    """

    user: User
    order_number: str
    items: List[OrderItem] = field(default_factory=list)
    status: OrderStatus = OrderStatus.PENDING
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def add_item(self, product: Product, quantity: int) -> None:
        """
        Add an item to the order.

        Args:
            product: The product to add
            quantity: Quantity to order

        Raises:
            ValueError: If quantity is invalid or product out of stock
        """
        if quantity <= 0:
            raise ValueError("Quantity must be positive")

        if not product.is_in_stock():
            raise ValueError(f"Product {product.sku} is out of stock")

        if product.stock_quantity < quantity:
            raise ValueError(f"Insufficient stock for {product.sku}")

        item = OrderItem(
            product=product,
            quantity=quantity,
            price_at_purchase=product.price
        )
        self.items.append(item)
        self._update_timestamp()

    def remove_item(self, sku: str) -> bool:
        """
        Remove an item from the order by SKU.

        Args:
            sku: The product SKU to remove

        Returns:
            True if item was removed, False if not found
        """
        for i, item in enumerate(self.items):
            if item.product.sku == sku:
                self.items.pop(i)
                self._update_timestamp()
                return True
        return False

    def get_total(self) -> Decimal:
        """
        Calculate total order amount.

        Returns:
            Total order price
        """
        return sum((item.get_total() for item in self.items), Decimal("0"))

    def get_item_count(self) -> int:
        """
        Get total number of items.

        Returns:
            Total quantity of all items
        """
        return sum(item.quantity for item in self.items)

    def update_status(self, status: OrderStatus) -> None:
        """
        Update order status.

        Args:
            status: New order status
        """
        self.status = status
        self._update_timestamp()

    def cancel(self) -> None:
        """Cancel the order."""
        if self.status in (OrderStatus.SHIPPED, OrderStatus.DELIVERED):
            raise ValueError("Cannot cancel shipped or delivered order")
        self.status = OrderStatus.CANCELLED
        self._update_timestamp()

    def _update_timestamp(self) -> None:
        """Update the updated_at timestamp."""
        self.updated_at = datetime.now()

    def to_dict(self) -> dict:
        """
        Convert order to dictionary.

        Returns:
            Dictionary representation of the order
        """
        return {
            "order_number": self.order_number,
            "user": self.user.to_dict(),
            "items": [
                {
                    "product": item.product.name,
                    "sku": item.product.sku,
                    "quantity": item.quantity,
                    "price": str(item.price_at_purchase),
                    "total": str(item.get_total()),
                }
                for item in self.items
            ],
            "status": self.status.value,
            "total": str(self.get_total()),
            "item_count": self.get_item_count(),
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }