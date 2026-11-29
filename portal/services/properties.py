import frappe
from frappe import _

# A plan the customer still has. Cancelled and Completed ones are history, not a plan on the property.
RUNNING_STATUSES = ("Trialling", "Active", "Past Due Date", "Unpaid")


def is_customer_address(address: str, customer: str) -> bool:
	"""An address belongs to a customer through the standard Dynamic Link row on the Address."""
	return bool(
		address
		and frappe.db.exists(
			"Dynamic Link",
			{"parenttype": "Address", "parent": address, "link_doctype": "Customer", "link_name": customer},
		)
	)


def assert_owns_property(address: str, customer: str) -> None:
	# Someone else's address looks the same as a missing one, so ids cannot be guessed
	if not is_customer_address(address, customer):
		frappe.throw(_("Not found"), frappe.DoesNotExistError)


def validate_service_address(subscription) -> None:
	"""A plan may only point at one of its own customer's addresses, or the portal would show it to someone else."""
	address = subscription.get("custom_service_address")
	if not address:
		return
	if subscription.party_type != "Customer" or not is_customer_address(address, subscription.party):
		frappe.throw(
			_("Service Address {0} is not an address of {1}. Link the address to the customer first.").format(
				address, subscription.party
			)
		)
