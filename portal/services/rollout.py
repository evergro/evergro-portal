import frappe
from frappe import _
from frappe.utils import get_url, nowdate, validate_email_address
from frappe_paystack.utils.recorded_email import send_recorded_email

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
	visits = get_upcoming_visits(names)
	card_holders = get_card_holders(names)
	rows = [
		{
			"customer": record.name,
			"customer_name": record.customer_name,
			"mobile_no": record.mobile_no or "",
			"email": emails.get(record.customer_primary_contact, ""),
			"is_subscriber": record.name in subscribers,
			"upcoming_visits": visits.get(record.name, {}).get("count", 0),
			"next_visit": visits.get(record.name, {}).get("next_date"),
			"has_card": record.name in card_holders,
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


def get_upcoming_visits(customers: list[str]) -> dict[str, dict]:
	"""Per customer: how many visits are still to come and the date of the next one."""
	records = frappe.get_all(
		"Service Visit",
		filters={"customer": ["in", customers], "status": "Upcoming", "scheduled_date": [">=", nowdate()]},
		fields=["customer", "count(name) as count", "min(scheduled_date) as next_date"],
		group_by="customer",
	)
	return {record.customer: {"count": record["count"], "next_date": record.next_date} for record in records}


def get_card_holders(customers: list[str]) -> set[str]:
	"""Customers with an active saved card. Only the customer field is read, never the card code."""
	return set(
		frappe.get_all(
			"Paystack Customer Authorization",
			filters={"customer": ["in", customers], "active": 1},
			pluck="customer",
		)
	)


# What a call returns for each customer
OUTCOME_INVITED = "Invited"
OUTCOME_SENT_AGAIN = "Invite sent again"
OUTCOME_LINKED = "Linked to an existing login"
OUTCOME_ALREADY_INVITED = "Already invited"
OUTCOME_ALREADY_ACTIVE = "Already active"
OUTCOME_NO_EMAIL = "No email"
OUTCOME_NOT_FOUND = "Not found"
OUTCOME_FAILED = "Failed"

INVITE_TEMPLATE = "Portal Invite"
CARD_PATH = "/portal/account/payments/card"


def invite_customers(customers: list[str], resend: bool = False) -> list[dict]:
	"""Give each customer a login and one invite email. Safe to run again: nobody is invited twice."""
	frappe.only_for("System Manager")
	names = list(dict.fromkeys(customers))
	rows = {row["customer"]: row for row in get_rollout_rows(names)}
	return [invite_customer(name, rows.get(name), resend) for name in names]


def invite_customer(customer: str, row: dict | None, resend: bool) -> dict:
	"""One customer in a savepoint, so a failure leaves nothing half done and the others carry on."""
	if not row:
		return {"customer": customer, "outcome": OUTCOME_NOT_FOUND}
	savepoint = f"invite_{frappe.generate_hash(length=8)}"
	frappe.db.savepoint(savepoint)
	try:
		outcome = get_invite_outcome(row, resend)
	except Exception as error:
		frappe.db.rollback(save_point=savepoint)
		frappe.log_error(
			title="Portal invite failed",
			message=type(error).__name__,
			reference_doctype="Customer",
			reference_name=customer,
		)
		return {"customer": customer, "outcome": OUTCOME_FAILED, "message": str(error)}
	return {"customer": customer, "outcome": outcome}


def get_invite_outcome(row: dict, resend: bool) -> str:
	if row["status"] == ACTIVE:
		return OUTCOME_ALREADY_ACTIVE
	if row["status"] == INVITED:
		return send_invite_again(row["customer"]) if resend else OUTCOME_ALREADY_INVITED
	if row["status"] == NO_EMAIL:
		return OUTCOME_NO_EMAIL
	return invite_ready_customer(row["customer"], row["email"])


def invite_ready_customer(customer: str, email: str) -> str:
	user = get_or_make_user(customer, email)
	is_already_invited = bool(frappe.db.exists("Portal User", {"parenttype": "Customer", "user": email}))
	has_logged_in = bool(user.last_login)
	add_portal_user_row(customer, user)
	if is_already_invited or has_logged_in:
		return OUTCOME_LINKED
	send_invite(user, customer)
	return OUTCOME_INVITED


def get_or_make_user(customer: str, email: str):
	if frappe.db.exists("User", email):
		user = frappe.get_doc("User", email)
		if not user.enabled:
			frappe.throw(_("The login for this email is disabled."))
		user.add_roles("Customer")
		return user
	contact = frappe.db.get_value("Customer", customer, "customer_primary_contact")
	first_name, last_name = frappe.db.get_value("Contact", contact, ["first_name", "last_name"])
	return frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": first_name or frappe.db.get_value("Customer", customer, "customer_name"),
			"last_name": last_name,
			"user_type": "Website User",
			"send_welcome_email": 0,
			"roles": [{"role": "Customer"}],
		}
	).insert(ignore_permissions=True)


def add_portal_user_row(customer: str, user) -> None:
	customer_doc = frappe.get_doc("Customer", customer)
	customer_doc.append("portal_users", {"user": user.name})
	customer_doc.save(ignore_permissions=True)


def send_invite_again(customer: str) -> str:
	users = frappe.get_all("Portal User", {"parenttype": "Customer", "parent": customer}, pluck="user")
	for name in users:
		send_invite(frappe.get_doc("User", name), customer)
	return OUTCOME_SENT_AGAIN


def send_invite(
	user, customer: str, template_name: str = INVITE_TEMPLATE, extra_values: dict | None = None
) -> None:
	"""Evergro's invite words with a new set-password link, sent as a Communication on the Customer.
	The Welcome email (spec 061) uses the same route with its own template and values.

	The Communication keeps the invite without the link, because anyone who can read the Customer could use it
	to log in as the customer. The Email Queue row is redacted once the mail is sent."""
	# Saving gives a login made before the redirect rule its portal redirect (portal.routing.set_portal_redirect)
	user.save(ignore_permissions=True)
	link = user._reset_password()
	site_url = get_url(allow_header_override=False)
	template = frappe.get_doc("Email Template", template_name)
	values = {
		"first_name": user.first_name or user.last_name or "user",
		"link": link,
		"card_url": get_url(CARD_PATH, allow_header_override=False),
		"site_url": site_url,
		**(extra_values or {}),
	}
	message = template.get_formatted_response(values)
	communication = send_recorded_email(
		recipients=[user.email],
		subject=template.get_formatted_subject(values),
		message=message,
		reference_doctype="Customer",
		reference_name=customer,
	)
	frappe.db.set_value("Communication", communication, "content", message.replace(link, site_url))
	frappe.db.set_value("Email Queue", {"communication": communication}, "redact_message_after_send", 1)
