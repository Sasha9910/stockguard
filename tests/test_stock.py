"""Tests for Inventory: CRUD, search/filter/sort and reports."""

import unittest
from datetime import date, timedelta

from inventory.exceptions import (DuplicateProductError, ProductNotFoundError,
                                  ValidationError)
from inventory.product import Product
from inventory.stock import Inventory

TODAY = date.today()


def build_inventory():
    """Inventory with a yogurt, apples and milk, with some stock in the store."""
    inventory = Inventory()
    yogurt = Product("P001", "Iogurte Natural", "Lacticínios", "un", 0.50, 5, 2, "A", "B")
    yogurt.receive_batch("L1", 10, TODAY + timedelta(days=2))
    yogurt.restock_store(10)
    apples = Product("P002", "Maçã Gala", "Frutas", "kg", 2.00, 1, 1, "A", "B")
    apples.receive_batch("L2", 20, TODAY + timedelta(days=9))
    apples.restock_store(4)
    milk = Product("P003", "Leite", "Lacticínios", "un", 1.00, 50, 5, "A", "B")
    for product in (yogurt, apples, milk):
        inventory.add(product)
    return inventory


class TestCrud(unittest.TestCase):
    def setUp(self):
        self.inventory = build_inventory()

    def test_find_is_case_insensitive(self):
        self.assertEqual(self.inventory.find("p002").name, "Maçã Gala")

    def test_find_missing_returns_none(self):
        self.assertIsNone(self.inventory.find("XXX"))

    def test_get_missing_raises(self):
        with self.assertRaises(ProductNotFoundError):
            self.inventory.get("XXX")

    def test_add_duplicate_raises(self):
        with self.assertRaises(DuplicateProductError):
            self.inventory.add(Product("p001", "Outro", "X", "un", 1, 0, 0, "a", "b"))

    def test_update_price(self):
        self.inventory.update_price("P001", 0.75)
        self.assertEqual(self.inventory.get("P001").price, 0.75)

    def test_update_price_rejects_negative(self):
        with self.assertRaises(ValidationError):
            self.inventory.update_price("P001", -1)
        self.assertEqual(self.inventory.get("P001").price, 0.50)

    def test_remove(self):
        self.inventory.remove("P003")
        self.assertEqual(len(self.inventory), 2)
        with self.assertRaises(ProductNotFoundError):
            self.inventory.remove("P003")


class TestSearchAndSort(unittest.TestCase):
    def setUp(self):
        self.inventory = build_inventory()

    def codes(self, products):
        return [p.code for p in products]

    def test_search_by_name_is_case_insensitive_substring(self):
        self.assertEqual(self.codes(self.inventory.search_by_name("iogu")), ["P001"])

    def test_filter_by_category(self):
        self.assertEqual(self.codes(self.inventory.filter_by_category("lacticínios")),
                         ["P001", "P003"])

    def test_select_with_custom_predicate(self):
        expensive = self.inventory.select(lambda p: p.price >= 1)
        self.assertEqual(self.codes(expensive), ["P002", "P003"])

    def test_sorted_by_price_descending(self):
        ordered = self.inventory.sorted_by("price", reverse=True)
        self.assertEqual(self.codes(ordered), ["P002", "P003", "P001"])

    def test_sorted_by_invalid_key(self):
        with self.assertRaises(ValidationError):
            self.inventory.sorted_by("colour")


class TestAlertsAndReports(unittest.TestCase):
    def setUp(self):
        self.inventory = build_inventory()

    def test_warehouse_alerts(self):
        # yogurt 0 <= 5, apples 16 > 1, milk 0 <= 50
        self.assertEqual([p.code for p in self.inventory.warehouse_alerts()],
                         ["P001", "P003"])

    def test_store_alerts(self):
        # yogurt 10 > 2, apples 4 > 1, milk 0 <= 5
        self.assertEqual([p.code for p in self.inventory.store_alerts()], ["P003"])

    def test_expiring_soon_returns_product_batch_pairs(self):
        pairs = self.inventory.expiring_soon()
        self.assertEqual([(p.code, b.number) for p, b in pairs], [("P001", "L1")])

    def test_categories_is_a_set(self):
        self.assertEqual(self.inventory.categories(), {"Lacticínios", "Frutas"})

    def test_group_by_category(self):
        groups = self.inventory.group_by_category()
        self.assertEqual([p.code for p in groups["Lacticínios"]], ["P001", "P003"])

    def test_summary_by_category(self):
        summary = self.inventory.summary_by_category()
        self.assertEqual(summary["Lacticínios"],
                         {"products": 2, "warehouse_value": 0.0, "store_value": 5.0})
        self.assertEqual(summary["Frutas"],
                         {"products": 1, "warehouse_value": 32.0, "store_value": 8.0})


if __name__ == "__main__":
    unittest.main()
