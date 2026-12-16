"""Persistence: JSON for the full inventory, CSV for import/export of products."""

import csv
import json
import os
import tempfile

from inventory.exceptions import (DuplicateProductError, InventoryError,
                                  StorageError, ValidationError)
from inventory.product import Product
from inventory.stock import Inventory

DEFAULT_PATH = os.path.join("data", "inventory.json")

CSV_FIELDS = ("code", "name", "category", "unit", "price", "warehouse_min",
              "store_min", "warehouse_location", "store_location")
CSV_EXPORT_FIELDS = CSV_FIELDS + ("warehouse_qty", "store_qty")


def save_inventory(inventory, path=DEFAULT_PATH):
    """Write the whole inventory (products and batches) to a JSON file.

    The data goes to a temporary file first and then replaces the target, so
    a crash while saving never leaves a half-written file behind.
    """
    data = {"version": 1, "products": [p.to_dict() for p in inventory.products]}
    directory = os.path.dirname(path) or "."
    tmp_name = None
    try:
        os.makedirs(directory, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=directory,
                                         delete=False, suffix=".tmp") as tmp:
            tmp_name = tmp.name
            json.dump(data, tmp, ensure_ascii=False, indent=2)
        os.replace(tmp_name, path)
    except OSError as error:
        if tmp_name and os.path.exists(tmp_name):
            os.remove(tmp_name)
        raise StorageError(f"Não foi possível guardar '{path}': {error}") from error


def load_inventory(path=DEFAULT_PATH):
    """Read an inventory from a JSON file written by :func:`save_inventory`."""
    try:
        with open(path, encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError as error:
        raise StorageError(f"Ficheiro '{path}' não encontrado.") from error
    except (OSError, json.JSONDecodeError) as error:
        raise StorageError(f"Não foi possível ler '{path}': {error}") from error

    inventory = Inventory()
    try:
        for item in data["products"]:
            inventory.add(Product.from_dict(item))
    except (KeyError, TypeError, ValueError, InventoryError) as error:
        raise StorageError(f"Dados inválidos em '{path}': {error!r}") from error
    return inventory


def export_csv(inventory, path):
    """Write one CSV row per product (without batches); return the row count."""
    try:
        with open(path, "w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=CSV_EXPORT_FIELDS)
            writer.writeheader()
            for product in inventory.products:
                row = product.to_dict()
                row["warehouse_qty"] = product.warehouse_qty
                row["store_qty"] = product.store_qty
                writer.writerow({field: row[field] for field in CSV_EXPORT_FIELDS})
    except OSError as error:
        raise StorageError(f"Não foi possível escrever '{path}': {error}") from error
    return len(inventory)


def import_csv(inventory, path):
    """Add the products found in a CSV file to ``inventory``.

    Imported products start without stock (batches are registered later).
    Invalid rows are skipped. Returns ``(added_count, errors)`` where
    ``errors`` is a list of messages such as ``"Linha 3: ..."``.
    """
    added, errors = 0, []
    try:
        with open(path, encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            missing = set(CSV_FIELDS) - set(reader.fieldnames or [])
            if missing:
                raise StorageError(
                    f"Colunas em falta no CSV: {', '.join(sorted(missing))}.")
            for line, row in enumerate(reader, start=2):
                try:
                    product = Product(
                        row["code"], row["name"], row["category"], row["unit"].strip(),
                        float(row["price"]),
                        float(row["warehouse_min"]), float(row["store_min"]),
                        row["warehouse_location"], row["store_location"])
                    inventory.add(product)
                    added += 1
                except (ValueError, TypeError, DuplicateProductError,
                        ValidationError) as error:
                    errors.append(f"Linha {line}: {error}")
    except FileNotFoundError as error:
        raise StorageError(f"Ficheiro '{path}' não encontrado.") from error
    except (OSError, UnicodeDecodeError, csv.Error) as error:
        raise StorageError(f"Não foi possível ler '{path}': {error}") from error
    return added, errors
