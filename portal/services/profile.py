import datetime
import hashlib
import re
from urllib.parse import urlencode

import frappe
from frappe import _
from frappe.utils import getdate, today

from portal.services import message_blocks
from portal.services.serializers import serialize_customer

PRIVATE_FILES_PREFIX = "/private/files/"
# A South African mobile number: 0 or +27 or 27, then 6, 7 or 8, then eight digits
SOUTH_AFRICAN_MOBILE = re.compile(r"^(?:\+?27|0)([678]\d{8})$")


class InvalidPhone(frappe.ValidationError):
	pass


class InvalidBirthday(frappe.ValidationError):
	pass


def get_image_url(image: str | None, doctype: str = "User", name: str | None = None) -> str | None:
	"""A URL the browser can load. A private file goes through get_private_image, which checks ownership."""
	if not image:
		return None
	if not image.startswith(PRIVATE_FILES_PREFIX):
		return image
	# No user name in the URL: the method serves the logged in user's own photo, and URLs end up in server logs.
	# The version changes with the picture, so a browser does not keep showing the old one. The method ignores it.
	version = hashlib.sha256(image.encode()).hexdigest()[:10]
	query = {"doctype": doctype, **({"name": name} if name else {}), "v": version}
	return f"/api/method/portal.api.portal.get_private_image?{urlencode(query)}"


def get_first_name(user) -> str:
	# A login with no name at all is greeted "there", not a server error
	return user.first_name or message_blocks.get_first_name(user.full_name)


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


def update_profile(phone: str, birthday: str | None) -> None:
	"""Only the logged in User's phone and birthday. The name and email change through Support."""
	user = frappe.get_doc("User", frappe.session.user)
	user.mobile_no = get_valid_phone(phone, user.name)
	user.birth_date = get_valid_birthday(birthday)
	user.save(ignore_permissions=True)


def get_valid_phone(phone: str, user: str) -> str:
	"""The number in one form, 0821234567, so the unique check on User.mobile_no compares like with like."""
	match = SOUTH_AFRICAN_MOBILE.match(re.sub(r"[\s()-]", "", phone or ""))
	if not match:
		frappe.throw(_("Enter a South African mobile number, like 082 123 4567."), InvalidPhone)
	number = "0" + match.group(1)
	if frappe.db.exists("User", {"mobile_no": number, "name": ("!=", user)}):
		frappe.throw(
			_("This number is on another account. Contact us and we will sort it out."), InvalidPhone
		)
	return number


def get_valid_birthday(birthday: str | None) -> str | None:
	if not birthday:
		return None
	# A date input sends YYYY-MM-DD; getdate would add a second message of its own
	try:
		date = datetime.date.fromisoformat(birthday)
	except ValueError:
		frappe.throw(_("Enter a real date."), InvalidBirthday)
	if date >= getdate(today()):
		frappe.throw(_("Your birthday must be in the past."), InvalidBirthday)
	return str(date)
