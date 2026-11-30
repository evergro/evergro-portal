import frappe

from portal.tests.utils import make_user


def make_customer(name: str, email: str | None = None, mobile_no: str | None = None) -> str:
	"""An enabled customer. ERPNext makes the primary Contact from the email and mobile number."""
	customer = frappe.get_doc(
		{
			"doctype": "Customer",
			"customer_name": name,
			"customer_type": "Individual",
			"customer_group": frappe.db.get_value("Customer Group", {"is_group": 0}),
			"territory": frappe.db.get_value("Territory", {"is_group": 0}),
			"email_id": email,
			"mobile_no": mobile_no,
		}
	)
	customer.insert(ignore_permissions=True)
	return customer.name


def link_login(customer: str, email: str, has_logged_in: bool = False) -> None:
	make_user(email)
	customer_doc = frappe.get_doc("Customer", customer)
	customer_doc.append("portal_users", {"user": email})
	customer_doc.save(ignore_permissions=True)
	if has_logged_in:
		frappe.db.set_value("User", email, "last_login", frappe.utils.now())
