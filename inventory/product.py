"""A product sold in the supermarket, stocked in a warehouse and in the store."""

from inventory.batch import Batch
from inventory.exceptions import InsufficientStockError, ValidationError
from inventory.validation import require_number, require_text


class Product:
    """A product with batches in the warehouse and in the store.

    Quantities are never stored directly: they are the sum of the batches,
    so the totals can not get out of sync with the batch list.
    """

    VALID_UNITS = ("un", "kg")

    def __init__(self, code, name, category, unit, price,
                 warehouse_min, store_min, warehouse_location, store_location):
        self.code = require_text(code, "código").upper()
        self.name = require_text(name, "nome")
        self.category = require_text(category, "categoria")
        self.unit = unit
        if unit not in self.VALID_UNITS:
            raise ValidationError("A unidade tem de ser 'un' ou 'kg'.")
        self.price = require_number(price, "preço")
        self.warehouse_min = self._check_amount(warehouse_min, "mínimo do armazém")
        self.store_min = self._check_amount(store_min, "mínimo da loja")
        self.warehouse_location = require_text(warehouse_location, "localização do armazém")
        self.store_location = require_text(store_location, "localização da loja")
        self.warehouse_batches = []
        self.store_batches = []

    # ----- quantities -----

    @property
    def warehouse_qty(self):
        """Total quantity in the warehouse."""
        return round(sum(b.quantity for b in self.warehouse_batches), 3)

    @property
    def store_qty(self):
        """Total quantity in the store."""
        return round(sum(b.quantity for b in self.store_batches), 3)

    def is_sold_by_weight(self):
        """Return True when the product is measured in kg."""
        return self.unit == "kg"

    def warehouse_alert(self):
        """Return True when warehouse stock is at or below its minimum."""
        return self.warehouse_qty <= self.warehouse_min

    def store_alert(self):
        """Return True when store stock is at or below its minimum."""
        return self.store_qty <= self.store_min

    def _check_amount(self, quantity, field, positive=False):
        """Validate a quantity, which must be a whole number for 'un' products."""
        require_number(quantity, field, 0, allow_equal=not positive)
        if not self.is_sold_by_weight() and quantity != int(quantity):
            raise ValidationError(f"O campo '{field}' tem de ser um número inteiro.")
        return quantity

    # ----- operations -----

    def set_price(self, price):
        """Change the unit price after validating it."""
        self.price = require_number(price, "preço")

    def receive_batch(self, number, quantity, expiry_date):
        """Register a batch arriving at the warehouse."""
        self._check_amount(quantity, "quantidade", positive=True)
        self.warehouse_batches.append(Batch(number, quantity, expiry_date))

    @staticmethod
    def _take_fefo(batches, quantity):
        """Remove ``quantity`` from ``batches``, earliest expiry first (FEFO).

        Returns a tuple of ``(batch_number, amount, expiry_date)`` tuples
        describing what was taken. Emptied batches are dropped from the list.
        """
        batches.sort(key=lambda b: b.expiry_date)
        taken = []
        for batch in batches:
            if quantity <= 0:
                break
            amount = min(batch.quantity, quantity)
            batch.quantity = round(batch.quantity - amount, 3)
            quantity = round(quantity - amount, 3)
            taken.append((batch.number, amount, batch.expiry_date))
        batches[:] = [b for b in batches if b.quantity > 0]
        return tuple(taken)

    def restock_store(self, quantity):
        """Move ``quantity`` from the warehouse to the store, FEFO order."""
        self._check_amount(quantity, "quantidade", positive=True)
        if quantity > self.warehouse_qty:
            raise InsufficientStockError(
                f"Stock insuficiente no armazém ({self.warehouse_qty:g} {self.unit}).")
        for number, amount, expiry in self._take_fefo(self.warehouse_batches, quantity):
            self.store_batches.append(Batch(number, amount, expiry))

    def sell(self, quantity):
        """Sell ``quantity`` from the store, FEFO order; return the sale total."""
        self._check_amount(quantity, "quantidade", positive=True)
        if quantity > self.store_qty:
            raise InsufficientStockError(
                f"Stock insuficiente na loja ({self.store_qty:g} {self.unit}).")
        self._take_fefo(self.store_batches, quantity)
        return round(quantity * self.price, 2)

    def expiring_batches(self, days=3):
        """Return the store batches expiring within ``days`` days (inclusive)."""
        return [b for b in self.store_batches if 0 <= b.days_until_expiry() <= days]

    # ----- persistence -----

    def to_dict(self):
        """Return a JSON-friendly representation, batches included."""
        return {
            "code": self.code,
            "name": self.name,
            "category": self.category,
            "unit": self.unit,
            "price": self.price,
            "warehouse_min": self.warehouse_min,
            "store_min": self.store_min,
            "warehouse_location": self.warehouse_location,
            "store_location": self.store_location,
            "warehouse_batches": [b.to_dict() for b in self.warehouse_batches],
            "store_batches": [b.to_dict() for b in self.store_batches],
        }

    @classmethod
    def from_dict(cls, data):
        """Build a product (and its batches) from the output of :meth:`to_dict`."""
        product = cls(data["code"], data["name"], data["category"], data["unit"],
                      data["price"], data["warehouse_min"], data["store_min"],
                      data["warehouse_location"], data["store_location"])
        product.warehouse_batches = [Batch.from_dict(b) for b in data["warehouse_batches"]]
        product.store_batches = [Batch.from_dict(b) for b in data["store_batches"]]
        return product
