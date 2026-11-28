from urllib.parse import quote

import frappe
from frappe import _


def get_contact_name(customer: str) -> str:
	"""The Contact that has the logged in user's email and is linked to the customer."""
	contact_name = frappe.db.sql(
		"""
		select contact_email.parent
		from `tabContact Email` contact_email
		join `tabDynamic Link` link
			on link.parent = contact_email.parent and link.parenttype = 'Contact'
		where contact_email.email_id = %s
			and link.link_doctype = 'Customer'
			and link.link_name = %s
		limit 1
		""",
		(frappe.session.user, customer),
	)
	if not contact_name:
		frappe.throw(_("No contact is linked to this login."), frappe.PermissionError)
	return contact_name[0][0]


def get_initials(full_name: str) -> str:
	return "".join(word[0] for word in full_name.split()[:2]).upper()


def get_image_url(contact) -> str | None:
	if not contact.image:
		return None
	if not contact.image.startswith("/private/files/"):
		return contact.image
	return f"/api/method/portal.api.portal.get_private_image?doctype=Contact&name={quote(contact.name)}"


def get_profile(customer: str) -> dict:
	contact = frappe.get_doc("Contact", get_contact_name(customer))
	customer_name, since = frappe.db.get_value("Customer", customer, ["customer_name", "creation"])
	birthday = contact.get("custom_birthday")
	return {
		"name": customer_name,
		"email": frappe.session.user,
		"phone": contact.mobile_no or contact.phone or "",
		"birthday": str(birthday) if birthday else "",
		"since": since.strftime("%B %Y"),
		"avatar": get_initials(customer_name),
		"image": get_image_url(contact),
	}
