"""Declining and reopening a quote with ERPNext's own Lost status and Lost Reasons (spec 050 Decision 5)."""

import frappe
from frappe import _

from portal.services import once_off_order, quote_link
from portal.services.whatsapp import marks

REASON = "Quotation Lost Reason"
REASONS = ("Too expensive", "Found someone else", "Not needed now", "Wrong scope", "Something else")
MAX_NOTE = 500


class QuoteNotDeclinable(frappe.ValidationError):
	pass


def decline(quotation, reason, note=None) -> None:
	lock(quotation)
	if quote_link.get_status(quotation) != "open":
		frappe.throw(_("This quote was already accepted or is closed."), QuoteNotDeclinable)
	if reason not in REASONS:
		frappe.throw(_("Choose a reason."), QuoteNotDeclinable)
	note = note.strip()[:MAX_NOTE] if isinstance(note, str) else ""
	with once_off_order.as_system_user():
		quotation.declare_enquiry_lost([{"lost_reason": reason}], [], note or None)


def reopen(quotation, comment: str | None = None) -> None:
	lock(quotation)
	if quote_link.get_status(quotation) != "declined" or quote_link.is_expired(quotation):
		frappe.throw(_("This quote can no longer be reopened."), QuoteNotDeclinable)
	# Someone who has answered us on WhatsApp gets no more follow-ups (spec 068)
	status = "Replied" if marks.has_answered(quotation.name) else "Open"
	quotation.db_set({"status": status, "order_lost_reason": None})
	frappe.db.delete("Quotation Lost Reason Detail", {"parent": quotation.name, "parenttype": "Quotation"})
	with once_off_order.as_system_user():
		quotation.reload()
		quotation.update_opportunity("Open")
		quotation.update_lead()
	quotation.add_comment("Comment", comment or _("Reopened by the customer on the quote page."))


def lock(quotation) -> None:
	"""Two taps, or accept and decline at once, cannot both win."""
	frappe.db.get_value("Quotation", quotation.name, "status", for_update=True)
	quotation.reload()
