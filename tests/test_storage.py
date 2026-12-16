"""Tests for JSON persistence and CSV import/export, using temporary files."""

import csv
import os
import tempfile
import unittest

from inventory.exceptions import StorageError
from inventory.sample import build_sample_inventory
from inventory.stock import Inventory
from inventory.storage import (CSV_FIELDS, export_csv, import_csv,
                               load_inventory, save_inventory)


class StorageTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def path(self, name):
        return os.path.join(self.tmp.name, name)

    def write(self, name, text):
        with open(self.path(name), "w", encoding="utf-8", newline="") as file:
            file.write(text)
        return self.path(name)


class TestJson(StorageTestCase):
    def test_save_and_load_round_trip(self):
        original = build_sample_inventory()
        save_inventory(original, self.path("inv.json"))
        loaded = load_inventory(self.path("inv.json"))
        self.assertEqual([p.to_dict() for p in loaded.products],
                         [p.to_dict() for p in original.products])

    def test_save_creates_missing_directory_and_leaves_no_temp_files(self):
        target = os.path.join(self.tmp.name, "sub", "inv.json")
        save_inventory(build_sample_inventory(), target)
        self.assertEqual(os.listdir(os.path.dirname(target)), ["inv.json"])

    def test_load_missing_file(self):
        with self.assertRaises(StorageError):
            load_inventory(self.path("nope.json"))

    def test_load_invalid_json(self):
        with self.assertRaises(StorageError):
            load_inventory(self.write("bad.json", "{not json"))

    def test_load_wrong_structure(self):
        with self.assertRaises(StorageError):
            load_inventory(self.write("bad.json", '{"products": [{"code": "P1"}]}'))

    def test_load_invalid_values(self):
        text = ('{"products": [{"code": "P1", "name": "X", "category": "Y", '
                '"unit": "un", "price": -5, "warehouse_min": 0, "store_min": 0, '
                '"warehouse_location": "a", "store_location": "b", '
                '"warehouse_batches": [], "store_batches": []}]}')
        with self.assertRaises(StorageError):
            load_inventory(self.write("bad.json", text))


class TestCsv(StorageTestCase):
    HEADER = ",".join(CSV_FIELDS)

    def test_export_writes_header_and_one_row_per_product(self):
        count = export_csv(build_sample_inventory(), self.path("out.csv"))
        self.assertEqual(count, 3)
        with open(self.path("out.csv"), encoding="utf-8", newline="") as file:
            rows = list(csv.DictReader(file))
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]["code"], "P001")
        self.assertEqual(rows[0]["store_qty"], "30")

    def test_export_then_import_recreates_products_without_stock(self):
        export_csv(build_sample_inventory(), self.path("out.csv"))
        inventory = Inventory()
        added, errors = import_csv(inventory, self.path("out.csv"))
        self.assertEqual((added, errors), (3, []))
        self.assertEqual(inventory.get("P002").price, 1.99)
        self.assertEqual(inventory.get("P002").warehouse_qty, 0)

    def test_import_skips_invalid_rows_and_reports_them(self):
        path = self.write("in.csv", self.HEADER + "\n"
                          "P1,Pão,Padaria,un,0.30,10,5,A,B\n"       # valid
                          "P2,Vinho,Bebidas,litro,5,1,1,A,B\n"      # bad unit
                          "P3,Queijo,Lacticínios,kg,abc,1,1,A,B\n"  # bad price
                          "P1,Pão,Padaria,un,0.30,10,5,A,B\n")      # duplicate
        inventory = Inventory()
        added, errors = import_csv(inventory, path)
        self.assertEqual(added, 1)
        self.assertEqual(len(errors), 3)
        self.assertTrue(errors[0].startswith("Linha 3"))

    def test_import_missing_columns(self):
        path = self.write("in.csv", "code,name\nP1,Pão\n")
        with self.assertRaises(StorageError):
            import_csv(Inventory(), path)

    def test_import_missing_file(self):
        with self.assertRaises(StorageError):
            import_csv(Inventory(), self.path("nope.csv"))


if __name__ == "__main__":
    unittest.main()
