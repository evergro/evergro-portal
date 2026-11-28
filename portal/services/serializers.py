from datetime import date, datetime

import frappe

DISPLAY_DATE_FORMAT = "%d %B %Y"


def get_date_fields(value: str | date | datetime | None, display_key: str = "date") -> dict:
	"""A date comes twice: a display string like "18 June 2025" and `isoDate` for sorting and forms.

	No value gives no keys, so an optional date can be merged in with `**` and stays absent."""
	if not value:
		return {}
	parsed = frappe.utils.getdate(value)
	return {display_key: parsed.strftime(DISPLAY_DATE_FORMAT), "isoDate": parsed.isoformat()}


def get_initials(full_name: str) -> str:
	return "".join(word[0] for word in full_name.split()[:2]).upper()


def serialize_customer(
	*,
	name: str,
	first_name: str,
	customer_name: str,
	email: str,
	phone: str,
	birthday: str,
	since: datetime,
	image: str | None,
) -> dict:
	return {
		"name": name,
		"firstName": first_name,
		"customerName": customer_name,
		"email": email,
		"phone": phone,
		"birthday": birthday,
		"since": since.strftime("%B %Y"),
		"avatar": get_initials(name),
		"image": image,
	}


def serialize_customer_account(*, customer: str, customer_name: str, is_active: bool) -> dict:
	return {"id": customer, "name": customer_name, "isActive": is_active}
