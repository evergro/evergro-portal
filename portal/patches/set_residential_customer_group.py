from portal.services import customer_defaults


def execute():
	"""Selling Settings customer group is Residential, so ERPNext's Lead to Customer needs no code of ours (spec 062).
	Safe to run twice: a group someone chose is kept."""
	customer_defaults.fill_default_customer_group()
