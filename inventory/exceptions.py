"""Custom exceptions for the inventory application.

Messages are written in Portuguese because they are shown to the user.
"""


class InventoryError(Exception):
    """Base class for every error raised on purpose by the application."""


class ValidationError(InventoryError):
    """An input value is missing, malformed or out of range."""


class ProductNotFoundError(InventoryError):
    """No product exists with the requested code."""


class DuplicateProductError(InventoryError):
    """A product with the same code already exists."""


class InsufficientStockError(InventoryError):
    """There is not enough stock to complete the operation."""


class StorageError(InventoryError):
    """A file could not be read, written or parsed."""
