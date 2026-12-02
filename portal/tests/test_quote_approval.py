"""A quote above the approval limit needs a Founder (spec 035 Phase 3)."""

import frappe
from frappe.model.workflow import apply_workflow
from frappe.tests.utils import FrappeTestCase

from portal.services import quote_approval
from portal.tests.test_quote_link import make_once_off_quote
from portal.tests.utils import make_customer_with_login

SETTINGS = "Evergro Portal Settings"


def make_quote(customer: str, rate: float):
	doc = make_once_off_quote(customer, submit=False)
	doc.items[0].rate = rate
	doc.save()
	return doc


class TestQuoteApproval(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		frappe.db.set_single_value(SETTINGS, "quote_approval_limit", 5000)
		self.customer = make_customer_with_login("quote-approval@example.com", "Quote Approval Customer")

	def test_the_workflow_ships_active_on_quotation(self):
		self.assertEqual(frappe.db.get_value("Workflow", quote_approval.WORKFLOW, "is_active"), 1)
		self.assertTrue(frappe.db.exists("Role", quote_approval.FOUNDER))

	def test_a_quote_of_6000_cannot_be_submitted_without_approval(self):
		quotation = make_quote(self.customer, 6000)
		with self.assertRaises(quote_approval.QuoteNeedsApproval):
			quotation.submit()
		quotation.reload()
		with self.assertRaises(frappe.ValidationError):
			apply_workflow(quotation, "Submit")

	def test_a_quote_of_6000_is_submitted_once_a_founder_approves(self):
		quotation = make_quote(self.customer, 6000)
		quotation = apply_workflow(quotation, "Request approval")
		self.assertEqual(quotation.workflow_state, quote_approval.PENDING)
		self.assertEqual(quotation.docstatus, 0)
		quotation = apply_workflow(quotation, "Approve")
		self.assertEqual(quotation.docstatus, 1)
		self.assertEqual(quotation.workflow_state, "Approved")

	def test_a_quote_of_4000_goes_straight_to_approved(self):
		quotation = make_quote(self.customer, 4000)
		with self.assertRaises(frappe.ValidationError):
			apply_workflow(quotation, "Request approval")
		quotation.reload()
		quotation = apply_workflow(quotation, "Submit")
		self.assertEqual(quotation.docstatus, 1)
