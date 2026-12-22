"""A clean, documented set of test users for hand and browser checks on a `.local` site. Never for production.

Run: scripts/seed_test_users.sh [site]   (it refuses a site that does not end in `.local`)
Safe to run twice: each person is made once and found again by email.

The three people
- New customer: `qa-new-customer@example.com`. Not made here. The tester signs up as this person on an offer page
  (`/offer/e2e-conversation`), which makes the Lead, Customer and login through the real flow. `reset_new_customer`
  clears them so the flow can be walked again.
- Existing customer: `qa-existing@example.com`, "Customer 14 Qa Existing Road". A portal login, one active weekly Standard
  plan, an open invoice and a paid one, past (completed) and upcoming visits, a priced property and no saved card.
- Staff: `qa-staff@example.com`, a System User for Desk with System Manager, Sales Manager, Sales User and Accounts Manager.

No password is stored here. Log in with `portal.tests.dev_session.make_session`, or set QA_EXISTING_PASSWORD and
QA_STAFF_PASSWORD in the shell before running to get a password login for the Playwright tests.
"""

import json
import os

import frappe
from frappe.utils import add_days, getdate, nowdate
from frappe.utils.password import update_password

from portal.tests.dev_session import _refuse_outside_dev
from portal.tests.e2e_seed import make_plan_and_crew, make_seeded_visit
from portal.tests.payment_utils import make_invoice, pay_invoice
from portal.tests.plan_utils import make_running_plan

NEW_EMAIL = "qa-new-customer@example.com"
EXISTING_EMAIL = "qa-existing@example.com"
STAFF_EMAIL = "qa-staff@example.com"
EXISTING_LINE = "14 Qa Existing Road"
STAFF_ROLES = ["System Manager", "Sales Manager", "Sales User", "Accounts Manager", "Accounts User"]
OFFER_SLUG = "e2e-conversation"
PAST_VISIT_WEEKS = 4


def seed() -> dict:
	_refuse_outside_dev()
	frappe.set_user("Administrator")
	make_sure_offer_exists()
	existing = seed_existing_customer()
	staff = seed_staff()
	# Without an agent every sign-up logs "Drawing check has no agent". Only when empty, and only on a dev site
	if not frappe.db.get_single_value("Evergro Portal Settings", "quote_follow_up_agent"):
		frappe.db.set_single_value("Evergro Portal Settings", "quote_follow_up_agent", staff)
	frappe.db.commit()
	summary = {"offer": f"/offer/{OFFER_SLUG}", "newCustomerEmail": NEW_EMAIL, **existing, "staff": staff}
	print(json.dumps(summary, indent=2))
	return summary


def make_sure_offer_exists() -> None:
	if not frappe.db.exists("Campaign", {"custom_slug": OFFER_SLUG}):
		from portal.tests.e2e_seed import seed_offer_flow

		seed_offer_flow()


def seed_existing_customer() -> dict:
	subscription = get_running_plan()
	if subscription:
		customer = frappe.db.get_value("Subscription", subscription, "party")
	else:
		customer, _address, subscription = make_running_plan(EXISTING_EMAIL, EXISTING_LINE)
	# A customer with no saved card: the card screen, the add-card flow and pay-by-link are what is checked
	frappe.db.delete("Paystack Customer Authorization", {"customer": customer})
	address = frappe.db.get_value("Subscription", subscription, "custom_service_address")
	add_past_visits(customer, address, subscription)
	invoices = add_invoices(customer)
	set_password_from_environment(EXISTING_EMAIL, "QA_EXISTING_PASSWORD")
	return {
		"existingEmail": EXISTING_EMAIL,
		"customer": customer,
		"subscription": subscription,
		"invoices": invoices,
	}


def get_running_plan() -> str | None:
	customer = frappe.db.get_value("Customer", {"customer_name": f"Customer {EXISTING_LINE}"})
	if not customer:
		return None
	return frappe.db.get_value("Subscription", {"party": customer, "status": ["in", ["Active", "Trialling"]]})


def add_past_visits(customer: str, address: str, subscription: str) -> None:
	if frappe.db.exists("Service Visit", {"subscription": subscription, "status": "Completed"}):
		return
	_plan, crew = make_plan_and_crew()
	today = getdate(nowdate())
	for week in range(1, PAST_VISIT_WEEKS + 1):
		make_seeded_visit(customer, address, subscription, crew, add_days(today, -7 * week))


def add_invoices(customer: str) -> list[str]:
	existing = frappe.get_all(
		"Sales Invoice", {"customer": customer, "docstatus": 1}, pluck="name", order_by="creation"
	)
	if existing:
		return existing
	paid = make_invoice(customer, rate=2205.4, days_ago=35, due_in=7, allocate_advances=0)
	pay_invoice(paid)
	open_invoice = make_invoice(customer, rate=2205.4, days_ago=3, due_in=7, allocate_advances=0)
	return [paid, open_invoice]


def seed_staff() -> str:
	if not frappe.db.exists("User", STAFF_EMAIL):
		frappe.get_doc(
			{
				"doctype": "User",
				"email": STAFF_EMAIL,
				"first_name": "Qa",
				"last_name": "Staff",
				"user_type": "System User",
				"send_welcome_email": 0,
				"roles": [{"role": role} for role in STAFF_ROLES],
			}
		).insert(ignore_permissions=True)
	set_password_from_environment(STAFF_EMAIL, "QA_STAFF_PASSWORD")
	return STAFF_EMAIL


def set_password_from_environment(email: str, variable: str) -> None:
	password = os.environ.get(variable)
	if password:
		update_password(email, password)
	frappe.db.set_value("User", email, "simultaneous_sessions", 50)


def reset_new_customer(email: str = NEW_EMAIL) -> None:
	"""Clears the Lead, Customer and login a sign-up made for this email, so the offer flow can be walked again."""
	_refuse_outside_dev()
	frappe.set_user("Administrator")
	for customer in frappe.get_all("Customer", {"email_id": email}, pluck="name", order_by="creation"):
		purge_customer(customer)
	for lead in frappe.get_all("Lead", {"email_id": email}, pluck="name", order_by="creation"):
		frappe.delete_doc("Lead", lead, force=True, ignore_permissions=True, delete_permanently=True)
	if frappe.db.exists("User", email):
		frappe.delete_doc("User", email, force=True, ignore_permissions=True, delete_permanently=True)
	frappe.db.commit()


def purge_customer(customer: str) -> None:
	"""Submitted documents are cancelled first, then everything the customer owns goes, then the customer."""
	from portal.tests.e2e_seed import delete_visit_names

	party = {"party_type": "Customer", "party": customer}
	for doctype, filters in (
		("Payment Request", party),
		("Payment Entry", party),
		("Sales Invoice", {"customer": customer}),
		("Subscription", party),
		("Quotation", {"quotation_to": "Customer", "party_name": customer}),
	):
		for name in frappe.get_all(doctype, filters, pluck="name", order_by="creation desc", limit=0):
			doc = frappe.get_doc(doctype, name)
			if doc.docstatus == 1:
				doc.cancel()
			frappe.delete_doc(doctype, name, force=True, ignore_permissions=True, delete_permanently=True)
	delete_visit_names(
		frappe.get_all("Service Visit", {"customer": customer}, pluck="name", limit=0, order_by="name")
	)
	for doctype in ("Customer Notification Setting", "Paystack Customer Authorization"):
		frappe.db.delete(doctype, {"customer": customer})
	frappe.delete_doc("Customer", customer, force=True, ignore_permissions=True, delete_permanently=True)
