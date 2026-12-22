"""The patch that deletes share keys of quotes that are gone (spec 035)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.patches import delete_orphan_quote_share_keys as patch


class TestOrphanShareKeys(FrappeTestCase):
	def test_only_the_keys_of_missing_quotes_go_and_a_second_run_changes_nothing(self):
		orphan = frappe.get_doc(
			{
				"doctype": "Document Share Key",
				"reference_doctype": "Quotation",
				"reference_docname": "SAL-QTN-GONE-1",
			}
		).insert(ignore_permissions=True, ignore_links=True)
		kept = frappe.db.get_value(
			"Document Share Key",
			{
				"reference_doctype": "Quotation",
				"reference_docname": ["in", frappe.get_all("Quotation", pluck="name", limit=1)],
			},
		)
		patch.execute()
		self.assertFalse(frappe.db.exists("Document Share Key", orphan.name))
		if kept:
			self.assertTrue(frappe.db.exists("Document Share Key", kept))
		patch.execute()
		self.assertEqual(patch.get_orphans(), [])
