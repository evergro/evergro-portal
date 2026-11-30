import frappe
from frappe.utils import validate_email_address

NO_EMAIL = "No email"
READY = "Ready to invite"
INVITED = "Invited"
ACTIVE = "Active"
STATUSES = (NO_EMAIL, READY, INVITED, ACTIVE)

# Statuses a subscription has while the customer is being served or billed
LIVE_SUBSCRIPTION_STATUSES = ("Active", "Unpaid", "Past Due Date", "Trialling")


def get_rollout_rows(customers: list[str] | None = None, subscribers_only: bool = False) -> list[dict]:
	"""One row per enabled customer: who can use the portal. The status is worked out, never stored."""
	filters = {"disabled": 0}
	if customers is not None:
		filters["name"] = ["in", customers]
	records = frappe.get_all(
		"Customer",
		filters=filters,
		fields=["name", "customer_name", "customer_primary_contact", "mobile_no"],
		order_by="customer_name",
	)
	names = [record.name for record in records]
	emails = get_primary_emails([record.customer_primary_contact for record in records])
	logins = get_logins(names)
	subscribers = get_subscribers(names)
	rows = [
		{
			"customer": record.name,
			"customer_name": record.customer_name,
			"mobile_no": record.mobile_no or "",
			"email": emails.get(record.customer_primary_contact, ""),
			"is_subscriber": record.name in subscribers,
			"status": get_status(
				emails.get(record.customer_primary_contact, ""), logins.get(record.name, [])
			),
		}
		for record in records
	]
	return [row for row in rows if row["is_subscriber"] or not subscribers_only]


def get_status(email: str, logins: list[dict]) -> str:
	if logins:
		return ACTIVE if any(login.last_login for login in logins) else INVITED
	return READY if email else NO_EMAIL


def get_primary_emails(contacts: list[str]) -> dict[str, str]:
	"""Contact name to a valid, lowercase email. A badly typed email counts as none."""
	records = frappe.get_all(
		"Contact", filters={"name": ["in", [name for name in contacts if name]]}, fields=["name", "email_id"]
	)
	emails = {record.name: (record.email_id or "").strip().lower() for record in records}
	return {name: email for name, email in emails.items() if email and validate_email_address(email)}


def get_logins(customers: list[str]) -> dict[str, list[dict]]:
	portal_users = frappe.get_all(
		"Portal User",
		filters={"parenttype": "Customer", "parent": ["in", customers]},
		fields=["parent", "user"],
	)
	last_logins = dict(
		frappe.get_all(
			"User",
			filters={"name": ["in", [row.user for row in portal_users]]},
			fields=["name", "last_login"],
			as_list=True,
		)
	)
	logins: dict[str, list[dict]] = {}
	for row in portal_users:
		logins.setdefault(row.parent, []).append(
			frappe._dict(user=row.user, last_login=last_logins.get(row.user))
		)
	return logins


def get_subscribers(customers: list[str]) -> set[str]:
	return set(
		frappe.get_all(
			"Subscription",
			filters={
				"party_type": "Customer",
				"party": ["in", customers],
				"status": ["in", LIVE_SUBSCRIPTION_STATUSES],
			},
			pluck="party",
		)
	)
