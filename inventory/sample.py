"""Demo data used the first time the application runs."""

from datetime import date, timedelta

from inventory.product import Product
from inventory.stock import Inventory


def build_sample_inventory(today=None):
    """Return an inventory with three demo products and batches."""
    today = today or date.today()
    inventory = Inventory()

    yogurt = Product("P001", "Iogurte Natural", "Lacticínios", "un", 0.45,
                     20, 6, "Câmara fria 1", "Corredor 5")
    yogurt.receive_batch("L-1003", 40, today + timedelta(days=2))
    yogurt.receive_batch("L-1007", 60, today + timedelta(days=15))
    yogurt.restock_store(30)

    apples = Product("P002", "Maçã Gala", "Frutas", "kg", 1.99,
                     10, 3, "Câmara fria 2", "Frutaria")
    apples.receive_batch("L-2001", 25.5, today + timedelta(days=10))
    apples.restock_store(2.5)

    milk = Product("P003", "Leite Meio-Gordo 1L", "Lacticínios", "un", 0.89,
                   24, 12, "Armazém B1", "Corredor 5")
    milk.receive_batch("L-3010", 18, today + timedelta(days=30))

    for product in (yogurt, apples, milk):
        inventory.add(product)
    return inventory
