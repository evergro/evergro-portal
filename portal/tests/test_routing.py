import frappe
from frappe.tests.utils import FrappeTestCase

from portal.routing import get_dashboard_url


class TestRouting(FrappeTestCase):
	def test_customer_goes_to_portal(self):
		customer = frappe.db.get_value("User", {"user_type": "Website User"})
		if not customer:
			self.skipTest("No Website User on this site")
		self.assertEqual(get_dashboard_url(customer), "/portal")

	def test_staff_goes_to_desk(self):
		self.assertEqual(get_dashboard_url("Administrator"), "/app")


class TestSetPortalRedirect(FrappeTestCase):
	def make_user(self, user_type: str, roles: list[str]):
		email = f"redirect-{frappe.generate_hash(length=8)}@example.com"
		return frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": "Redirect",
				"user_type": user_type,
				"send_welcome_email": 0,
				"roles": [{"role": role} for role in roles],
			}
		).insert(ignore_permissions=True)

	def test_a_customer_login_goes_to_the_portal_after_setting_a_password(self):
		user = self.make_user("Website User", ["Customer"])
		self.assertEqual(user.redirect_url, "/portal")

	def test_staff_do_not_get_a_redirect(self):
		user = self.make_user("System User", ["Customer", "System Manager"])
		self.assertFalse(user.redirect_url)

	def test_a_redirect_that_was_set_stays(self):
		user = self.make_user("Website User", ["Customer"])
		user.redirect_url = "/portal/account/payments/card"
		user.save(ignore_permissions=True)
		self.assertEqual(user.redirect_url, "/portal/account/payments/card")

	def test_setting_the_password_with_the_link_returns_the_portal(self):
		from frappe.core.doctype.user.user import update_password

		user = self.make_user("Website User", ["Customer"])
		key = user._reset_password(send_email=False).split("key=")[-1]
		frappe.local.login_manager = type("Login", (), {"login_as": lambda self, user: None})()
		self.assertEqual(update_password(new_password="Zx9#kLm2!qWe7Rt", key=key), "/portal")


class TestCustomersStayWebsiteUsers(FrappeTestCase):
	make_user = TestSetPortalRedirect.make_user

	def add_role_the_way_wiki_does(self, user, role: str) -> None:
		if frappe.db.exists("Has Role", {"parent": user.name, "role": role}):
			return
		frappe.get_doc(
			{
				"doctype": "Has Role",
				"parent": user.name,
				"parenttype": "User",
				"parentfield": "roles",
				"role": role,
			}
		).insert(ignore_permissions=True)

	def test_a_customer_given_the_wiki_role_stays_a_website_user_on_save(self):
		user = self.make_user("Website User", ["Customer"])
		self.add_role_the_way_wiki_does(user, "Wiki User")
		user = frappe.get_doc("User", user.name)
		user.save(ignore_permissions=True)
		self.assertEqual(user.user_type, "Website User")
		self.assertNotIn("Wiki User", [row.role for row in user.roles])

	def test_staff_keep_the_wiki_role(self):
		user = self.make_user("System User", ["Customer", "System Manager"])
		self.add_role_the_way_wiki_does(user, "Wiki User")
		user = frappe.get_doc("User", user.name)
		user.save(ignore_permissions=True)
		self.assertEqual(user.user_type, "System User")
		self.assertIn("Wiki User", [row.role for row in user.roles])
