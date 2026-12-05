import frappe
from frappe.utils import flt

from portal.services.area_pricing import SETTINGS
from portal.services.quote_approval import WORKFLOW


def execute():
	"""No Founder approval for now (owner, 2026-12-05; spec 050). The code and records stay, so it can be switched on
	again. Safe to run twice."""
	# Only a stored limit is written: the first saved field of a Single makes the unsaved ones read empty
	if flt(frappe.db.get_single_value(SETTINGS, "quote_approval_limit")):
		frappe.db.set_single_value(SETTINGS, "quote_approval_limit", 0)
	if frappe.db.get_value("Workflow", WORKFLOW, "is_active"):
		workflow = frappe.get_doc("Workflow", WORKFLOW)
		workflow.is_active = 0
		workflow.save(ignore_permissions=True)
