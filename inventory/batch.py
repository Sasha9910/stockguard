"""A batch (lote): a quantity of one product sharing the same expiry date."""

from datetime import date

from inventory.validation import require_number, require_text


class Batch:
    """Quantity of a product with its own batch number and expiry date."""

    def __init__(self, number, quantity, expiry_date):
        self.number = require_text(number, "lote").upper()
        self.quantity = require_number(quantity, "quantidade", 0, allow_equal=False)
        if not isinstance(expiry_date, date):
            raise TypeError("expiry_date must be a datetime.date")
        self.expiry_date = expiry_date

    def days_until_expiry(self, today=None):
        """Return the number of days left (negative if already expired)."""
        today = today or date.today()
        return (self.expiry_date - today).days

    def is_expired(self, today=None):
        """Return True if the expiry date has already passed."""
        return self.days_until_expiry(today) < 0

    def to_dict(self):
        """Return a JSON-friendly representation of the batch."""
        return {
            "number": self.number,
            "quantity": self.quantity,
            "expiry_date": self.expiry_date.isoformat(),
        }

    @classmethod
    def from_dict(cls, data):
        """Build a batch from the output of :meth:`to_dict`."""
        return cls(data["number"], data["quantity"],
                   date.fromisoformat(data["expiry_date"]))
