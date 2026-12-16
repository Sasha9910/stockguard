"""Tests for Batch and Product: validation, FEFO and serialisation."""

import unittest
from datetime import date, timedelta

from inventory.batch import Batch
from inventory.exceptions import InsufficientStockError, ValidationError
from inventory.product import Product

TODAY = date.today()


def make_product(unit="un"):
    """Return a valid product for the tests."""
    return Product("p001", "Iogurte", "Lacticínios", unit, 0.50, 10, 5,
                   "Armazém A", "Corredor 1")


class TestBatch(unittest.TestCase):
    def test_days_until_expiry(self):
        batch = Batch("l1", 5, TODAY + timedelta(days=4))
        self.assertEqual(batch.days_until_expiry(), 4)
        self.assertFalse(batch.is_expired())

    def test_expired_batch(self):
        self.assertTrue(Batch("l1", 5, TODAY - timedelta(days=1)).is_expired())

    def test_rejects_non_positive_quantity(self):
        with self.assertRaises(ValidationError):
            Batch("l1", 0, TODAY)

    def test_dict_round_trip(self):
        batch = Batch("l1", 2.5, TODAY)
        copy = Batch.from_dict(batch.to_dict())
        self.assertEqual(copy.to_dict(), batch.to_dict())


class TestProductValidation(unittest.TestCase):
    def test_code_is_normalised_to_upper_case(self):
        self.assertEqual(make_product().code, "P001")

    def test_rejects_invalid_unit(self):
        with self.assertRaises(ValidationError):
            Product("P1", "X", "Y", "litro", 1, 0, 0, "a", "b")

    def test_rejects_negative_price(self):
        with self.assertRaises(ValidationError):
            Product("P1", "X", "Y", "un", -1, 0, 0, "a", "b")

    def test_rejects_empty_name(self):
        with self.assertRaises(ValidationError):
            Product("P1", "  ", "Y", "un", 1, 0, 0, "a", "b")

    def test_rejects_nan_price(self):
        with self.assertRaises(ValidationError):
            Product("P1", "X", "Y", "un", float("nan"), 0, 0, "a", "b")

    def test_unit_products_need_whole_quantities(self):
        with self.assertRaises(ValidationError):
            make_product("un").receive_batch("L1", 1.5, TODAY)

    def test_weight_products_accept_decimals(self):
        product = make_product("kg")
        product.receive_batch("L1", 1.5, TODAY)
        self.assertEqual(product.warehouse_qty, 1.5)


class TestProductStock(unittest.TestCase):
    def setUp(self):
        self.product = make_product()
        self.product.receive_batch("L-LATE", 10, TODAY + timedelta(days=20))
        self.product.receive_batch("L-SOON", 10, TODAY + timedelta(days=2))

    def test_quantity_is_sum_of_batches(self):
        self.assertEqual(self.product.warehouse_qty, 20)
        self.assertEqual(self.product.store_qty, 0)

    def test_restock_uses_fefo_and_moves_stock(self):
        self.product.restock_store(15)
        self.assertEqual(self.product.warehouse_qty, 5)
        self.assertEqual(self.product.store_qty, 15)
        # the earliest-expiring batch (10) is fully moved, 5 come from the other
        remaining = self.product.warehouse_batches
        self.assertEqual([(b.number, b.quantity) for b in remaining], [("L-LATE", 5)])

    def test_restock_more_than_warehouse_fails_without_changes(self):
        with self.assertRaises(InsufficientStockError):
            self.product.restock_store(21)
        self.assertEqual(self.product.warehouse_qty, 20)

    def test_sell_returns_total_and_reduces_stock(self):
        self.product.restock_store(10)
        total = self.product.sell(4)
        self.assertEqual(total, 2.0)
        self.assertEqual(self.product.store_qty, 6)

    def test_sell_more_than_store_fails(self):
        self.product.restock_store(5)
        with self.assertRaises(InsufficientStockError):
            self.product.sell(6)

    def test_sell_rejects_zero_quantity(self):
        self.product.restock_store(5)
        with self.assertRaises(ValidationError):
            self.product.sell(0)

    def test_alerts_trigger_at_minimum(self):
        self.assertFalse(self.product.warehouse_alert())   # 20 > 10
        self.assertTrue(self.product.store_alert())        # 0 <= 5
        self.product.restock_store(10)
        self.assertTrue(self.product.warehouse_alert())    # 10 <= 10

    def test_expiring_batches_only_looks_at_the_store(self):
        self.assertEqual(self.product.expiring_batches(), [])
        self.product.restock_store(10)  # moves L-SOON (expires in 2 days)
        self.assertEqual([b.number for b in self.product.expiring_batches()], ["L-SOON"])

    def test_weight_products_do_not_leave_float_residue(self):
        apples = make_product("kg")
        apples.receive_batch("L1", 0.3, TODAY + timedelta(days=5))
        apples.restock_store(0.1)
        apples.restock_store(0.2)
        self.assertEqual(apples.warehouse_qty, 0)
        self.assertEqual(apples.warehouse_batches, [])

    def test_dict_round_trip_keeps_batches(self):
        self.product.restock_store(10)
        copy = Product.from_dict(self.product.to_dict())
        self.assertEqual(copy.to_dict(), self.product.to_dict())


if __name__ == "__main__":
    unittest.main()
