"""A quote above the approval limit needs a Founder before it is submitted (spec 035 Decision 7).

The Workflow **Quotation approval** gives staff the buttons. A submit that skips the Workflow (the API, a script) is
refused here, so the rule has one place that cannot be gone around."""

import frappe
from frappe import _
from frappe.utils import flt

from portal.services.area_pricing import SETTINGS

WORKFLOW = "Quotation approval"
FOUNDER = "Founder"
PENDING = "Pending approval"
# Until the owner names who holds Founder, a System Manager may approve too (spec 035 open question 1)
APPROVER_ROLES = [FOUNDER, "System Manager"]
SALES_ROLES = ["Sales User"]


class QuoteNeedsApproval(frappe.ValidationError):
	pass


def get_limit_condition(operator: str) -> str:
	# The workflow's safe globals have no get_single_value; get_value on a Single reads a string, so float() it
	return f'doc.grand_total {operator} float(frappe.db.get_value("{SETTINGS}", None, "quote_approval_limit") or 0)'


def get_limit() -> float:
	return flt(frappe.db.get_single_value(SETTINGS, "quote_approval_limit"))


def needs_approval(quotation) -> bool:
	limit = get_limit()
	return bool(limit) and flt(quotation.grand_total) > limit


def check_approval(quotation, method=None) -> None:
	"""Quotation before_submit: above the limit, only an approver moving it on from Pending approval may submit."""
	if not needs_approval(quotation):
		return
	before = quotation.get_doc_before_save()
	was_pending = bool(before) and before.get("workflow_state") == PENDING
	if not was_pending or set(APPROVER_ROLES).isdisjoint(frappe.get_roles()):
		frappe.throw(
			_("Quote {0} is above {1}, so a Founder must approve it before it is submitted.").format(
				quotation.name, frappe.format_value(get_limit(), {"fieldtype": "Currency"})
			),
			QuoteNeedsApproval,
		)
