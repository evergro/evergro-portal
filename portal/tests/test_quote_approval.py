"""Founder approval above the limit (spec 035 Phase 3), switched off for now (spec 050): these tests switch it on."""

import frappe
from frappe.model.workflow import apply_workflow
from frappe.tests.utils import FrappeTestCase

from portal.patches import make_quotation_approval_workflow, switch_off_quote_approval
from portal.services import quote_approval
from portal.tests.test_quote_link import make_once_off_quote
from portal.tests.utils import make_customer_with_login

SETTINGS = "Evergro Portal Settings"


def set_workflow_active(is_active: int) -> None:
	workflow = frappe.get_doc("Workflow", quote_approval.WORKFLOW)
	workflow.is_active = is_active
	workflow.save(ignore_permissions=True)


def make_quote(customer: str, rate: float):
	doc = make_once_off_quote(customer, submit=False)
	doc.items[0].rate = rate
	doc.save()
	return doc


def make_sales_user() -> str:
	email = "quote-approval-sales@example.com"
	if not frappe.db.exists("User", email):
		frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": "Sales",
				"send_welcome_email": 0,
				"roles": [{"role": "Sales User"}],
			}
		).insert(ignore_permissions=True)
	return email


class TestQuoteApproval(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		make_quotation_approval_workflow.execute()
		set_workflow_active(1)
		# The rollback does not clear the cached workflow
		self.addCleanup(frappe.clear_cache, doctype="Quotation")
		frappe.db.set_single_value(SETTINGS, "quote_approval_limit", 5000)
		self.customer = make_customer_with_login("quote-approval@example.com", "Quote Approval Customer")

	def test_switching_off_is_safe_to_run_twice_and_staff_submit_any_amount(self):
		switch_off_quote_approval.execute()
		switch_off_quote_approval.execute()
		self.assertEqual(frappe.db.get_value("Workflow", quote_approval.WORKFLOW, "is_active"), 0)
		self.assertEqual(quote_approval.get_limit(), 0)
		self.assertEqual(frappe.get_meta(SETTINGS).get_field("quote_approval_limit").default, "0")
		quotation = make_quote(self.customer, 60000)
		sales = make_sales_user()
		frappe.set_user(sales)
		self.addCleanup(frappe.set_user, "Administrator")
		# The standard Submit button saves the draft with docstatus 1
		quotation = frappe.get_doc("Quotation", quotation.name)
		quotation.submit()
		self.assertEqual((quotation.docstatus, quotation.status), (1, "Open"))

	def test_the_workflow_and_the_founder_role_exist(self):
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
