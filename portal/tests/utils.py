import frappe

TEST_PASSWORD = "Test-Pass-12345!"


def make_user(email: str, full_name: str | None = None) -> str:
	if frappe.db.exists("User", email):
		return email
	first_name, _, last_name = (full_name or email.split("@")[0].title()).partition(" ")
	frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": first_name,
			"last_name": last_name,
			"user_type": "Website User",
			"send_welcome_email": 0,
			"new_password": TEST_PASSWORD,
			"roles": [{"role": "Customer"}],
		}
	).insert(ignore_permissions=True)
	return email


def make_customer_with_login(
	email: str, customer_name: str | None = None, user_name: str | None = None
) -> str:
	"""A customer and a login with a Portal User row. The person is the User. Returns the customer name.

	Call it again with the same email to give one person a second customer."""
	make_user(email, user_name)
	customer = frappe.get_doc(
		{
			"doctype": "Customer",
			"customer_name": customer_name or f"Test {email}",
			"customer_type": "Individual",
			"customer_group": frappe.db.get_value("Customer Group", {"is_group": 0}),
			"territory": frappe.db.get_value("Territory", {"is_group": 0}),
		}
	)
	customer.append("portal_users", {"user": email})
	customer.insert(ignore_permissions=True)
	return customer.name


def make_user_without_customer(email: str) -> str:
	return make_user(email, "Loner Test")


def get_type_keys(type_name: str) -> list[str]:
	"""The keys of a TypeScript type in frontend/src/types/index.ts. A Vitest test keeps the file in step with it."""
	import json

	path = frappe.get_app_path("portal", "..", "frontend", "src", "types", "keys.json")
	with open(path) as keys_file:
		return json.load(keys_file)[type_name]
