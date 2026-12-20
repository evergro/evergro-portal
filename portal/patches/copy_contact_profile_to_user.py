import frappe

from portal.services.photo_sync import attach_private_copy


def execute():
	"""Copy a customer's birthday, mobile number and photo from their Contact into the matching User.

	Only blank User fields are filled. Nothing is overwritten, and the Contact is left as it is."""
	for user in frappe.get_all(
		"User", filters={"user_type": "Website User", "name": ["!=", "Guest"]}, pluck="name"
	):
		contact = get_contact_values(user)
		if contact:
			copy_blank_fields(user, contact)


def get_contact_values(user: str) -> dict:
	"""The first non-empty value of each field across the contacts that have the user's email."""
	has_birthday = frappe.db.has_column("Contact", "custom_birthday")
	fields = ["name", "mobile_no", "image"] + (["custom_birthday"] if has_birthday else [])
	contacts = frappe.get_all(
		"Contact",
		filters={"name": ["in", frappe.get_all("Contact Email", {"email_id": user}, pluck="parent")]},
		fields=fields,
		order_by="creation asc",
	)
	values = {}
	for target, source in (
		("mobile_no", "mobile_no"),
		("birth_date", "custom_birthday"),
		("user_image", "image"),
	):
		holder = next((contact for contact in contacts if contact.get(source)), None)
		if holder:
			values[target] = (holder[source], holder.name)
	return values


def copy_blank_fields(user: str, contact_values: dict) -> None:
	current = frappe.db.get_value("User", user, list(contact_values), as_dict=True)
	for field, (value, contact_name) in contact_values.items():
		if current[field]:
			continue
		# User.mobile_no is unique: two logins on contacts with one number cannot both have it
		if field == "mobile_no" and frappe.db.exists("User", {"mobile_no": value, "name": ["!=", user]}):
			continue
		if field == "user_image":
			value = give_photo_to_user(value, contact_name, user)
		frappe.db.set_value("User", user, field, value, update_modified=False)


def give_photo_to_user(file_url: str, contact_name: str, user: str) -> str:
	attach_private_copy(file_url, ("Contact", contact_name), ("User", user), "user_image")
	return file_url
