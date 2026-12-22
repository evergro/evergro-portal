import frappe
from frappe.utils import add_days, nowdate

from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_service_item

SECRET_CODE = "AUTH_must_never_leave_the_server"
INVOICE_ITEM = "Test Monthly Lawn Care"
# What frappe_paystack asks Paystack about a reference. Tests answer it with FakePaystack, never the network
VERIFY = "frappe_paystack.utils.attempts.paystack_transaction"


def make_card(
	customer: str, last4: str = "4242", default: int = 0, active: int = 1, brand: str = "visa "
) -> str:
	card = frappe.get_doc(
		{
			"doctype": "Paystack Customer Authorization",
			"customer": customer,
			"company": frappe.defaults.get_global_default("company"),
			"brand": brand,
			"card_type": brand,
			"channel": "card",
			"reusable": 1,
			"active": active,
			"custom_default": default,
			"last4": last4,
			"exp_month": "8",
			"exp_year": "2030",
			"signature": f"SIG_{customer}_{last4}",
			"authorization_code": SECRET_CODE,
		}
	).insert(ignore_permissions=True)
	return card.name


def make_invoice(
	customer: str,
	rate: float = 800,
	days_ago: int = 0,
	due_in: int = 7,
	submit: bool = True,
	remarks: str | None = None,
	allocate_advances: int = 1,
) -> str:
	"""A submitted invoice posted `days_ago` days back and due `due_in` days after that. The customer's unallocated
	payments (the R1 card check) go to it unless `allocate_advances` is 0."""
	posting_date = add_days(nowdate(), -days_ago)
	invoice = frappe.get_doc(
		{
			"doctype": "Sales Invoice",
			"customer": customer,
			"company": frappe.defaults.get_global_default("company"),
			"set_posting_time": 1,
			"posting_date": posting_date,
			"due_date": add_days(posting_date, due_in),
			# The test's own due date, not the terms the customer group fetches (spec 046): the due date is checked
			# against the template, so the template is cleared as well
			"payment_terms_template": "",
			"payment_schedule": [{"due_date": add_days(posting_date, due_in), "invoice_portion": 100}],
			"items": [{"item_code": make_service_item(INVOICE_ITEM), "qty": 1, "rate": rate}],
			"remarks": remarks,
			"allocate_advances_automatically": allocate_advances,
		}
	).insert(ignore_permissions=True)
	if submit:
		invoice.submit()
	return invoice.name


def pay_invoice(invoice: str, amount: float | None = None) -> str:
	from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry

	entry = get_payment_entry("Sales Invoice", invoice, party_amount=amount)
	entry.reference_no = f"TEST-{invoice}"
	entry.reference_date = nowdate()
	entry.insert(ignore_permissions=True)
	entry.submit()
	return entry.name


class FakePaystack:
	"""Paystack as the checkout sees it: each reference it was sent, and what became of it."""

	def __init__(self, outcome: str = "success"):
		self.outcome = outcome
		self.transactions = {}

	def record(
		self, reference: str, status: str, amount: float, metadata: dict, card_last4: str | None = None
	) -> None:
		self.transactions[reference] = {
			**(self.card(card_last4) if card_last4 else {}),
			"status": status,
			"reference": reference,
			"gateway_response": "Approved" if status == "success" else "Insufficient funds",
			"amount": round(amount * 100),
			"currency": "ZAR",
			"id": abs(hash(reference)) % 10**9,
			"metadata": metadata,
		}

	@staticmethod
	def card(last4: str) -> dict:
		"""The card Paystack returns with a successful charge, which frappe_paystack saves."""
		return {
			"authorization": {
				"authorization_code": f"AUTH_{last4}",
				"signature": f"SIG_card_{last4}",
				"last4": last4,
				"exp_month": "09",
				"exp_year": "2031",
				"card_type": "visa ",
				"brand": "visa",
				"channel": "card",
				"reusable": True,
			},
			"customer": {"email": "card-update@example.com", "customer_code": "CUS_test"},
		}

	def charge(self, **kwargs) -> dict:
		self.record(kwargs["reference"], self.outcome, kwargs["amount"], kwargs["metadata"])
		return self.transactions[kwargs["reference"]]

	def verify(self, company: str, reference: str) -> dict | None:
		return self.transactions.get(reference)


def get_customer(email: str, customer_name: str) -> str:
	# A declined charge commits (frappe_paystack keeps the failure), so a customer can outlive a test run
	return frappe.db.exists("Customer", customer_name) or make_customer_with_login(email, customer_name)


def receive_money(customer: str, amount: float, company: str | None = None) -> str:
	"""A submitted payment against no invoice, as staff or a late settlement book it."""
	company = company or frappe.defaults.get_global_default("company")
	account = frappe.db.get_value(
		"Account", {"company": company, "account_type": ["in", ["Cash", "Bank"]], "is_group": 0}
	)
	entry = frappe.get_doc(
		{
			"doctype": "Payment Entry",
			"payment_type": "Receive",
			"party_type": "Customer",
			"party": customer,
			"company": company,
			"paid_amount": amount,
			"received_amount": amount,
			"paid_to": account,
			"reference_no": f"TEST-{frappe.generate_hash(length=8)}",
			"reference_date": nowdate(),
		}
	).insert(ignore_permissions=True)
	entry.submit()
	return entry.name
