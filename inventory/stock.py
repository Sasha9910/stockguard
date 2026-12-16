"""The inventory: a collection of products with search, sort and reports."""

from collections import defaultdict
from functools import reduce

from inventory.exceptions import (DuplicateProductError, ProductNotFoundError,
                                  ValidationError)

# Dictionary of key functions: maps a sort option to how to compute it.
SORT_KEYS = {
    "name": lambda p: p.name.lower(),
    "price": lambda p: p.price,
    "warehouse_qty": lambda p: p.warehouse_qty,
    "store_qty": lambda p: p.store_qty,
}


class Inventory:
    """Products indexed by code (a dict, so lookups are O(1))."""

    def __init__(self):
        self._products = {}

    @property
    def products(self):
        """List of all products, in insertion order."""
        return list(self._products.values())

    def __len__(self):
        return len(self._products)

    # ----- create / read / update / delete -----

    def add(self, product):
        """Add a product; raise DuplicateProductError if its code is taken."""
        if product.code in self._products:
            raise DuplicateProductError(
                f"Já existe um produto com o código {product.code}.")
        self._products[product.code] = product

    def find(self, code):
        """Return the product with ``code`` or None."""
        return self._products.get(code.strip().upper())

    def get(self, code):
        """Return the product with ``code``; raise ProductNotFoundError if missing."""
        product = self.find(code)
        if product is None:
            raise ProductNotFoundError(f"Produto '{code}' não encontrado.")
        return product

    def update_price(self, code, price):
        """Change the price of a product."""
        self.get(code).set_price(price)

    def remove(self, code):
        """Remove a product from the inventory."""
        product = self.get(code)
        del self._products[product.code]

    # ----- search, filter, sort (higher-order functions) -----

    def select(self, predicate):
        """Return the products for which ``predicate(product)`` is true."""
        return list(filter(predicate, self.products))

    def search_by_name(self, text):
        """Return products whose name contains ``text`` (case-insensitive)."""
        text = text.lower()
        return self.select(lambda p: text in p.name.lower())

    def filter_by_category(self, category):
        """Return products of ``category`` (case-insensitive)."""
        category = category.lower()
        return self.select(lambda p: p.category.lower() == category)

    def sorted_by(self, key, reverse=False):
        """Return products sorted by one of the keys in SORT_KEYS."""
        if key not in SORT_KEYS:
            raise ValidationError(f"Critério de ordenação inválido: {key}")
        return sorted(self.products, key=SORT_KEYS[key], reverse=reverse)

    # ----- alerts -----

    def warehouse_alerts(self):
        """Products whose warehouse stock reached the minimum."""
        return self.select(lambda p: p.warehouse_alert())

    def store_alerts(self):
        """Products whose store stock reached the minimum."""
        return self.select(lambda p: p.store_alert())

    def expiring_soon(self, days=3):
        """Return ``(product, batch)`` tuples for store batches expiring soon."""
        return [(p, b) for p in self.products for b in p.expiring_batches(days)]

    # ----- reports (dicts, sets, reduce) -----

    def categories(self):
        """Return the set of distinct categories."""
        return {p.category for p in self.products}

    def group_by_category(self):
        """Return a dict mapping each category to its list of products."""
        groups = defaultdict(list)
        for product in self.products:
            groups[product.category].append(product)
        return dict(groups)

    @staticmethod
    def stock_value(products, location="store"):
        """Total value (qty * price) of ``products`` in 'store' or 'warehouse'."""
        qty = (lambda p: p.store_qty) if location == "store" else (lambda p: p.warehouse_qty)
        return round(reduce(lambda total, p: total + qty(p) * p.price, products, 0.0), 2)

    def summary_by_category(self):
        """Return a nested dict: category -> product count and stock values."""
        return {
            category: {
                "products": len(products),
                "warehouse_value": self.stock_value(products, "warehouse"),
                "store_value": self.stock_value(products, "store"),
            }
            for category, products in sorted(self.group_by_category().items())
        }
