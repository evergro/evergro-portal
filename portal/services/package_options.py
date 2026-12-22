"""Which Item is sold for each package and frequency (spec 070 Decision 4).

The package Items (Essential, Standard, Premium) stay the definitions: their Product Bundle says what each includes. The
**Offer Package Option** table on Evergro Portal Settings names the Item the customer buys for each frequency. Explicit
rows, not a naming rule."""

import frappe

OPTION = "Offer Package Option"
SETTINGS = "Evergro Portal Settings"


def get_options() -> list[dict]:
	return frappe.get_all(
		OPTION,
		filters={"parent": SETTINGS, "parenttype": SETTINGS},
		fields=["package", "frequency", "item"],
		order_by="idx asc",
	)


def get_sold_items() -> list[str]:
	return [row.item for row in get_options()]


def is_sold_item(item_code: str) -> bool:
	"""An Item a customer buys one of: its price is the customer's own, never a general one."""
	return item_code in get_sold_items()


def get_definition(item_code: str) -> str:
	"""The package an Item belongs to. Any other Item, and a definition itself, is its own."""
	return next((row.package for row in get_options() if row.item == item_code), item_code)


def get_sold_item(package: str, frequency: str) -> str | None:
	return next(
		(row.item for row in get_options() if (row.package, row.frequency) == (package, frequency)), None
	)
