"""Text interface for the supermarket inventory application."""

import math
import os
from datetime import date, datetime

from inventory.exceptions import InventoryError, StorageError
from inventory.product import Product
from inventory.sample import build_sample_inventory
from inventory.storage import (DEFAULT_PATH, export_csv, import_csv,
                               load_inventory, save_inventory)


# ----- input helpers (retry until the user types something valid) -----

def read_text(prompt):
    """Ask for a non-empty text."""
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("Erro: o campo não pode ficar vazio.")


def read_number(prompt, integer=False):
    """Ask for a finite, non-negative number (comma or dot as decimal mark)."""
    while True:
        value = input(prompt).strip().replace(",", ".")
        try:
            number = int(value) if integer else float(value)
        except ValueError:
            print("Erro: valor inválido.")
            continue
        if not math.isfinite(number) or number < 0:
            print("Erro: o valor tem de ser um número não negativo.")
            continue
        return number


def read_quantity(product, prompt):
    """Ask for a quantity: whole numbers for 'un' products, decimals for 'kg'."""
    return read_number(f"{prompt} ({product.unit}): ",
                       integer=not product.is_sold_by_weight())


def read_date(prompt):
    """Ask for a date in dd/mm/yyyy format."""
    while True:
        value = input(prompt).strip()
        try:
            return datetime.strptime(value, "%d/%m/%Y").date()
        except ValueError:
            print("Erro: use o formato dd/mm/aaaa.")


def ask_product(inventory):
    """Ask for a product code and return the product (ProductNotFoundError if missing)."""
    return inventory.get(read_text("Código do produto: "))


# ----- output helpers -----

def show_products(products):
    """Print a table of products."""
    if not products:
        print("Nenhum produto encontrado.")
        return
    print(f"\n{'Código':<7}{'Nome':<22}{'Categoria':<14}{'Preço':>9}"
          f"{'Armazém':>10}{'Loja':>9}")
    print("-" * 71)
    for p in products:
        print(f"{p.code:<7}{p.name:<22}{p.category:<14}"
              f"{p.price:>6.2f}€/{p.unit:<2}"
              f"{p.warehouse_qty:>8g}{p.store_qty:>9g}")


def show_product_detail(product):
    """Print every field of a product and its batches."""
    print(f"\n{product.code} — {product.name} ({product.category})")
    print(f"Preço: {product.price:.2f} €/{product.unit}")
    print(f"Armazém: {product.warehouse_qty:g} {product.unit} "
          f"(mín. {product.warehouse_min:g}) — {product.warehouse_location}")
    print(f"Loja:    {product.store_qty:g} {product.unit} "
          f"(mín. {product.store_min:g}) — {product.store_location}")
    for label, batches in (("Armazém", product.warehouse_batches),
                           ("Loja", product.store_batches)):
        for b in sorted(batches, key=lambda b: b.expiry_date):
            print(f"  [{label}] Lote {b.number}: {b.quantity:g} {product.unit}, "
                  f"validade {b.expiry_date:%d/%m/%Y}")


# ----- menu actions: each receives the inventory and may raise InventoryError -----

def list_products(inventory):
    """List all products, sorted by a chosen field."""
    print("\nOrdenar por: 1) Nome  2) Preço  3) Stock armazém  4) Stock loja")
    keys = {"1": "name", "2": "price", "3": "warehouse_qty", "4": "store_qty"}
    key = keys.get(input("Opção [1]: ").strip(), "name")
    show_products(inventory.sorted_by(key))


def search_products(inventory):
    """Search by name, filter by category or show one product in detail."""
    print("\n1) Pesquisar por nome  2) Filtrar por categoria  3) Ver detalhe")
    option = input("Opção: ").strip()
    if option == "1":
        show_products(inventory.search_by_name(read_text("Texto a pesquisar: ")))
    elif option == "2":
        show_products(inventory.filter_by_category(read_text("Categoria: ")))
    elif option == "3":
        show_product_detail(ask_product(inventory))
    else:
        print("Opção inválida.")


def add_product(inventory):
    """Create a new product from user input."""
    code = read_text("Código: ").upper()
    if inventory.find(code):
        print("Erro: já existe um produto com esse código.")
        return False
    name = read_text("Nome: ")
    category = read_text("Categoria: ")
    unit = ""
    while unit not in Product.VALID_UNITS:
        unit = input("Unidade (un/kg): ").strip().lower()
    price = read_number(f"Preço por {unit} (€): ")
    integer = unit == "un"
    warehouse_min = read_number("Stock mínimo no armazém: ", integer)
    store_min = read_number("Stock mínimo na loja: ", integer)
    warehouse_location = read_text("Localização no armazém: ")
    store_location = read_text("Localização na loja: ")

    inventory.add(Product(code, name, category, unit, price, warehouse_min,
                          store_min, warehouse_location, store_location))
    print(f"Produto {code} adicionado.")
    return True


def update_price(inventory):
    """Change the price of an existing product."""
    product = ask_product(inventory)
    price = read_number(f"Novo preço (atual {product.price:.2f} €): ")
    product.set_price(price)
    print("Preço atualizado.")
    return True


def remove_product(inventory):
    """Remove a product after confirmation."""
    product = ask_product(inventory)
    if input(f"Remover '{product.name}'? (s/n): ").strip().lower() != "s":
        print("Operação cancelada.")
        return False
    inventory.remove(product.code)
    print("Produto removido.")
    return True


def receive_batch(inventory):
    """Register a batch arriving at the warehouse."""
    product = ask_product(inventory)
    number = read_text("Número do lote: ").upper()
    quantity = read_quantity(product, "Quantidade")
    expiry = read_date("Data de validade (dd/mm/aaaa): ")
    if expiry < date.today():
        print("Erro: o lote já está fora da validade.")
        return False
    product.receive_batch(number, quantity, expiry)
    print(f"Lote {number} registado no armazém.")
    return True


def restock_store(inventory):
    """Move stock from the warehouse to the store."""
    product = ask_product(inventory)
    print(f"Disponível no armazém: {product.warehouse_qty:g} {product.unit}")
    product.restock_store(read_quantity(product, "Quantidade a repor"))
    print(f"Loja reposta. Stock na loja: {product.store_qty:g} {product.unit}")
    return True


def sell_product(inventory):
    """Register a sale from the store stock."""
    product = ask_product(inventory)
    quantity = read_quantity(product, "Quantidade vendida")
    total = product.sell(quantity)
    print(f"Venda registada: {quantity:g} {product.unit} de {product.name} "
          f"= {total:.2f} €")
    return True


def show_alerts(inventory):
    """Show low-stock and soon-to-expire alerts."""
    print("\n== Stock baixo no armazém ==")
    show_products(inventory.warehouse_alerts())
    print("\n== Stock baixo na loja (repor) ==")
    show_products(inventory.store_alerts())
    print("\n== Lotes na loja a expirar em 3 dias ou menos ==")
    expiring = inventory.expiring_soon()
    if not expiring:
        print("Nenhum lote a expirar.")
    for product, batch in expiring:
        days = batch.days_until_expiry()
        when = "hoje" if days == 0 else f"em {days} dia(s)"
        print(f"  {product.name} — lote {batch.number}: "
              f"{batch.quantity:g} {product.unit}, expira {when}")


def show_summary(inventory):
    """Show product count and stock value per category."""
    summary = inventory.summary_by_category()
    if not summary:
        print("Inventário vazio.")
        return
    print(f"\n{'Categoria':<16}{'Produtos':>9}{'Valor armazém':>16}{'Valor loja':>13}")
    print("-" * 54)
    for category, data in summary.items():
        print(f"{category:<16}{data['products']:>9}"
              f"{data['warehouse_value']:>14.2f} €{data['store_value']:>11.2f} €")


def export_products(inventory):
    """Export the products to a CSV file."""
    path = read_text("Ficheiro CSV de destino [ex.: data/produtos.csv]: ")
    count = export_csv(inventory, path)
    print(f"{count} produto(s) exportado(s) para {path}.")
    return False


def import_products(inventory):
    """Import products from a CSV file, reporting invalid rows."""
    path = read_text("Ficheiro CSV de origem: ")
    added, errors = import_csv(inventory, path)
    print(f"{added} produto(s) importado(s).")
    for message in errors:
        print(f"  Ignorado — {message}")
    return added > 0


MENU = """
========= GESTÃO DE INVENTÁRIO =========
 1) Listar produtos
 2) Pesquisar / filtrar
 3) Adicionar produto
 4) Atualizar preço
 5) Remover produto
 6) Receber lote (entrada no armazém)
 7) Repor loja
 8) Registar venda
 9) Alertas
10) Resumo por categoria
11) Exportar produtos (CSV)
12) Importar produtos (CSV)
 0) Sair
========================================"""

# Dispatch table: menu option -> function. An action returns True when it
# changed the data, and the inventory is then saved to disk.
ACTIONS = {
    "1": list_products,
    "2": search_products,
    "3": add_product,
    "4": update_price,
    "5": remove_product,
    "6": receive_batch,
    "7": restock_store,
    "8": sell_product,
    "9": show_alerts,
    "10": show_summary,
    "11": export_products,
    "12": import_products,
}


def load_or_create_inventory(path=DEFAULT_PATH):
    """Load the saved inventory, or create and save demo data on first run.

    If the file exists but is unreadable, StorageError is raised and the file
    is left untouched (it is never overwritten with demo data).
    """
    if os.path.exists(path):
        return load_inventory(path)
    inventory = build_sample_inventory()
    save_inventory(inventory, path)
    print("Primeira execução: foram criados dados de exemplo.")
    return inventory


def main():
    """Run the menu loop until the user chooses to exit."""
    try:
        inventory = load_or_create_inventory()
    except StorageError as error:
        print(f"Erro: {error}")
        print("Corrija ou apague o ficheiro de dados e tente novamente.")
        return

    while True:
        print(MENU)
        try:
            option = input("Opção: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nAté à próxima!")
            break
        if option == "0":
            print("Até à próxima!")
            break
        action = ACTIONS.get(option)
        if action is None:
            print("Opção inválida.")
            continue
        try:
            changed = action(inventory)
            if changed:
                save_inventory(inventory)
        except InventoryError as error:
            print(f"Erro: {error}")
        except (EOFError, KeyboardInterrupt):
            print("\nOperação cancelada.")


if __name__ == "__main__":
    main()
