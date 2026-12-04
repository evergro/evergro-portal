"""The seed moves an add-on production already sells into Offer Add-ons without changing where its revenue posts."""

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.services import offer_catalogue

CODE = "SRV-POOP-SCOOP-ADDON"
OLD_GROUP = "_Test Add-on Old Group"


class TestSeedExistingAddOns(FrappeTestCase):
	def setUp(self):
		self.company = frappe.defaults.get_global_default("company")
		self.account = frappe.db.get_value(
			"Account", {"company": self.company, "root_type": "Income", "is_group": 0}, "name"
		)
		if not frappe.db.exists("Item Group", OLD_GROUP):
			frappe.get_doc(
				{
					"doctype": "Item Group",
					"item_group_name": OLD_GROUP,
					"parent_item_group": "All Item Groups",
				}
			).insert()
		group = frappe.get_doc("Item Group", OLD_GROUP)
		group.set("item_group_defaults", [{"company": self.company, "income_account": self.account}])
		group.save()
		offer_catalogue.seed()
		item = frappe.get_doc("Item", CODE)
		item.set("item_defaults", [])
		item.item_group = OLD_GROUP
		item.save()

	def test_add_on_moves_and_keeps_its_income_account(self):
		offer_catalogue.move_existing_add_ons()
		item = frappe.get_doc("Item", CODE)
		self.assertEqual(item.item_group, offer_catalogue.ADD_ONS_GROUP)
		row = next(d for d in item.item_defaults if d.company == self.company)
		self.assertEqual(row.income_account, self.account)

	def test_seed_runs_with_an_add_on_in_another_group(self):
		offer_catalogue.seed()
		self.assertEqual(frappe.db.get_value("Item", CODE, "item_group"), offer_catalogue.ADD_ONS_GROUP)
