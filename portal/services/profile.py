import frappe

from portal.services.serializers import serialize_customer

PRIVATE_FILES_PREFIX = "/private/files/"


def get_image_url(user_image: str | None) -> str | None:
	if not user_image:
		return None
	if not user_image.startswith(PRIVATE_FILES_PREFIX):
		return user_image
	# No name in the URL: the method serves the logged in user's own photo, and URLs end up in server logs
	return "/api/method/portal.api.portal.get_private_image?doctype=User"


def get_first_name(user) -> str:
	return user.first_name or user.full_name.split()[0]


def get_profile(customer: str) -> dict:
	"""The person is the User. The customer only gives the customer name and the customer since date."""
	user = frappe.db.get_value(
		"User",
		frappe.session.user,
		["full_name", "first_name", "mobile_no", "phone", "birth_date", "user_image"],
		as_dict=True,
	)
	customer_name, since = frappe.db.get_value("Customer", customer, ["customer_name", "creation"])
	return serialize_customer(
		name=user.full_name,
		first_name=get_first_name(user),
		customer_name=customer_name,
		email=frappe.session.user,
		phone=user.mobile_no or user.phone or "",
		birthday=str(user.birth_date) if user.birth_date else "",
		since=since,
		image=get_image_url(user.user_image),
	)
