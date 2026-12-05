"""A clean-up bought at sign-up is a Sales Order invoiced once on its delivery day (spec 029 Phase 3)."""

import frappe
from frappe.utils import getdate, nowdate

from portal.services import offers, once_off_order
from portal.tests.test_offer_flow import make_question
from portal.tests.test_offer_sign_up import SignUpCase


class TestOnceOffOrder(SignUpCase):
	def setUp(self):
		super().setUp()
		frappe.set_user("Administrator")
		campaign = frappe.get_doc("Campaign", offers.find_campaign_name(self.slug))
		campaign.append("custom_questions", make_question("lastcut", "long", "Add add-on", "SRV-CLEANUP"))
		campaign.save(ignore_permissions=True)
		frappe.set_user("Guest")

	def test_a_clean_up_gets_one_invoice_on_its_delivery_date_and_none_twice(self):
		result = self.sign_up(
			selection=self.selection(
				answers={"lastcut": "long"}, add_ons=["SRV-POOP-SCOOP-ADDON", "SRV-CLEANUP"]
			)
		)
		frappe.set_user("Administrator")
		self.assertEqual(result["onceOff"], ["SRV-CLEANUP"])
		order = frappe.get_doc("Sales Order", {"customer": result["customer"]})
		self.assertEqual((order.docstatus, str(order.delivery_date)), (1, result["firstVisit"]))
		self.assertEqual([item.item_code for item in order.items], ["SRV-CLEANUP"])
		self.assertNotIn(order.name, once_off_order.get_due_orders())
		frappe.db.set_value("Sales Order", order.name, "delivery_date", nowdate())
		once_off_order.invoice_due_orders()
		once_off_order.invoice_due_orders()
		invoices = frappe.get_all(
			"Sales Invoice Item", filters={"sales_order": order.name, "docstatus": 1}, pluck="parent"
		)
		self.assertEqual(len(invoices), 1)
		invoice = frappe.get_doc("Sales Invoice", invoices[0])
		# The clean-up is priced from the property's weekly Premium month (spec 045), as the order holds it
		self.assertEqual((invoice.due_date, invoice.grand_total), (getdate(nowdate()), order.grand_total))

	def test_the_monthly_total_leaves_the_clean_up_out(self):
		with_clean_up = self.sign_up(
			selection=self.selection(answers={"lastcut": "long"}, add_ons=["SRV-CLEANUP"])
		)
		self.assertNotIn(
			"SRV-CLEANUP",
			[row.plan for row in frappe.get_doc("Subscription", with_clean_up["subscription"]).plans],
		)
		self.assertEqual(with_clean_up["perMonth"] % 650 == 0, False)
