import frappe
from erpnext.controllers.website_list_for_contact import get_parents_for_user
from frappe import _

from portal.services import sign_up_chase, sign_up_lock


class NotLinkedToCustomer(frappe.PermissionError):
	"""The login works but belongs to no customer. A subclass, so the screen can tell it from an expired session."""


# The user default that remembers which of their customers a person last chose
ACTIVE_CUSTOMER_KEY = "portal_customer"


def get_customers_for_session() -> list[str]:
	"""The customers the logged in user belongs to, by name. Disabled customers are left out."""
	if frappe.session.user == "Guest":
		frappe.throw(_("Please log in."), frappe.PermissionError)

	linked = get_parents_for_user("Customer")
	if not linked:
		return []
	enabled = frappe.get_all("Customer", filters={"name": ["in", linked], "disabled": 0}, pluck="name")
	# With nothing else, a cancelled sign-up is still theirs: the Finish screen offers Start again (spec 064)
	return sorted(enabled or [name for name in linked if sign_up_chase.is_cancelled(name)])


def get_customer_for_session(allow_unpaid: bool = False) -> str:
	"""The active customer. A sign-up that has not paid yet is refused unless the caller is part of paying (spec 064)."""
	customer = get_active_customer()
	if not allow_unpaid:
		sign_up_lock.assert_paid(customer)
	return customer


def get_active_customer() -> str:
	customers = get_customers_for_session()
	if not customers:
		frappe.throw(_("Your login is not linked to a customer account."), NotLinkedToCustomer)

	# The stored choice is checked against their customers every time, so it can never name someone else's
	chosen = frappe.defaults.get_user_default(ACTIVE_CUSTOMER_KEY)
	return chosen if chosen in customers else customers[0]


def switch_customer_for_session(customer: str) -> None:
	if customer not in get_customers_for_session():
		frappe.throw(_("Not found"), frappe.DoesNotExistError)
	frappe.defaults.set_user_default(ACTIVE_CUSTOMER_KEY, customer)


def assert_owns(doctype: str, name: str, customer: str, customer_field: str = "customer") -> None:
	# A record that is not theirs looks the same as one that does not exist, so ids cannot be guessed.
	if not name or frappe.db.get_value(doctype, name, customer_field) != customer:
		frappe.throw(_("Not found"), frappe.DoesNotExistError)
