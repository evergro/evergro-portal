"""The one payment alert on Home (spec 073): a declined card or an overdue invoice, worked out live and never stored.

It stays silent whenever money may already be on its way, so nobody is asked to pay twice."""

import frappe
from frappe.utils import add_to_date, flt, get_datetime, getdate, now_datetime, nowdate
from frappe_paystack.utils.card_charge import UNBOOKED_STATUSES, has_unbooked_charge
from frappe_paystack.utils.customer_kind import is_commercial
from frappe_paystack.utils.overdue_collection import LINK_IN_USE_MINUTES

INVOICE = "Sales Invoice"
DUNNING = "Dunning"
PAYMENT_LOG = "Paystack Payment Log"
DECLINED, OVERDUE = "declined", "overdue"
# Below a cent is nothing owed
NOTHING = 0.005


def get_payment_alert(customer: str) -> dict | None:
	problems = [problem for invoice in get_open_invoices(customer) if (problem := get_problem(invoice))]
	amount = flt(sum(problem["amount"] for problem in problems), 2)
	if not problems or get_unallocated_money(customer) >= amount - NOTHING:
		return None
	declined = [problem for problem in problems if problem["reason"] == DECLINED]
	return {
		"reason": DECLINED if declined else OVERDUE,
		"isCardDeclined": any(problem["isCard"] for problem in declined),
		"count": len(problems),
		"invoice": problems[0]["invoice"] if len(problems) == 1 else None,
		"amount": amount,
		"isByTransfer": any(problem["isByTransfer"] for problem in problems),
	}


def get_open_invoices(customer: str) -> list:
	return frappe.get_all(
		INVOICE,
		filters={
			"customer": customer,
			"docstatus": 1,
			"is_return": 0,
			"outstanding_amount": [">", 0],
		},
		fields=["name", "customer", "company", "due_date", "outstanding_amount", "amended_from"],
		order_by="due_date asc, name asc",
	)


def get_problem(invoice) -> dict | None:
	"""Why this invoice needs the customer, or None."""
	amount = get_amount_owed(invoice)
	if amount <= NOTHING:
		return None
	versions = get_versions(invoice)
	logs = get_payment_logs(versions)
	if is_money_on_its_way(versions, logs):
		return None
	# A commercial group pays by EFT, so it is never told about a card
	is_by_transfer = is_commercial(invoice.customer, invoice.company)
	failed = None if is_by_transfer else get_unanswered_failure(versions, logs)
	if not failed and getdate(invoice.due_date) >= getdate(nowdate()):
		return None
	return {
		"invoice": invoice.name,
		"amount": amount,
		"reason": DECLINED if failed else OVERDUE,
		"isCard": bool(failed and failed.customer_authorization),
		"isByTransfer": is_by_transfer,
	}


def get_amount_owed(invoice) -> float:
	"""Less the credit notes that keep their own balance instead of lowering the invoice's."""
	credits = frappe.get_all(
		INVOICE,
		filters={"return_against": invoice.name, "docstatus": 1, "outstanding_amount": ["<", 0]},
		pluck="outstanding_amount",
	)
	return flt(flt(invoice.outstanding_amount) + sum(credits), 2)


def get_versions(invoice) -> list[str]:
	"""The invoice and the ones it amends: a late fee replaces IN-1 by IN-1-1, and the charge was on IN-1."""
	names, parent = [invoice.name], invoice.amended_from
	while parent and parent not in names:
		names.append(parent)
		parent = frappe.db.get_value(INVOICE, parent, "amended_from")
	return names


def get_payment_logs(versions: list[str]) -> list:
	"""The invoice's Payment Logs, and those of the reminders (Dunnings) that ask for it."""
	dunnings = frappe.get_all("Overdue Payment", filters={"sales_invoice": ["in", versions]}, pluck="parent")
	logs = []
	for doctype, names in ((INVOICE, versions), (DUNNING, dunnings)):
		if names:
			logs += frappe.get_all(
				PAYMENT_LOG,
				filters={"linked_doctype": doctype, "linked_docname": ["in", names]},
				fields=[
					"name",
					"status",
					"modified",
					"customer_authorization",
					"linked_doctype",
					"linked_docname",
				],
				order_by="modified asc",
			)
	return logs


def is_recent(moment) -> bool:
	return get_datetime(moment) > add_to_date(now_datetime(), minutes=-LINK_IN_USE_MINUTES)


def is_money_on_its_way(versions: list[str], logs: list) -> bool:
	"""In flight, or just made."""
	# A charge to a card that is not answered yet, or money waiting to be booked
	charged = {(log.linked_doctype, log.linked_docname) for log in logs if log.status in UNBOOKED_STATUSES}
	if any(has_unbooked_charge(doctype, name) for doctype, name in charged):
		return True
	if any(log.status in ("Pending", "Completed") and is_recent(log.modified) for log in logs):
		return True
	return any(row.docstatus == 0 or is_recent(row.creation) for row in get_payment_rows(versions))


def get_payment_rows(versions: list[str]) -> list:
	"""The draft and submitted Payment Entry rows that name the invoice."""
	return frappe.get_all(
		"Payment Entry Reference",
		filters={"reference_doctype": INVOICE, "reference_name": ["in", versions], "docstatus": ["<", 2]},
		fields=["docstatus", "creation"],
	)


def get_unanswered_failure(versions: list[str], logs: list):
	"""The newest failed payment, when no money has reached the invoice since."""
	failed = next((log for log in reversed(logs) if log.status == "Failed"), None)
	if not failed:
		return None
	paid = [log.modified for log in logs if log.status == "Completed"]
	paid += [row.creation for row in get_payment_rows(versions) if row.docstatus == 1]
	return None if any(get_datetime(moment) > get_datetime(failed.modified) for moment in paid) else failed


def get_unallocated_money(customer: str) -> float:
	"""Money received and not yet put against an invoice: it may well be for these."""
	amounts = frappe.get_all(
		"Payment Entry",
		filters={
			"party_type": "Customer",
			"party": customer,
			"payment_type": "Receive",
			"docstatus": 1,
			"unallocated_amount": [">", 0],
		},
		pluck="unallocated_amount",
	)
	return flt(sum(amounts), 2)
