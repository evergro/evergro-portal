"""The new-device login email, the password-changed email and the email login link (spec 061, lane 5b3)."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.services import login_link, login_security
from portal.tests.test_customer_messages import switch
from portal.tests.utils import make_customer_with_login

IPHONE = (
	"Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
	"Version/17.0 Mobile/15E148 Safari/604.1"
)
IPHONE_NEWER = IPHONE.replace("17_0", "18_1").replace("Version/17.0", "Version/18.1")
WINDOWS = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
SUBJECT = ("like", "Evergro Landscapers: new login to your portal,%")
PASSWORD_CHANGED = ("like", "Evergro Landscapers: your portal password was changed,%")


def get_sent(user: str, subject: str | tuple) -> list:
	return frappe.get_all(
		"Communication",
		filters={"reference_doctype": "User", "reference_name": user, "subject": subject},
		pluck="content",
	)


class TestNewDeviceLogin(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		# A new login for each test: the devices a test remembers stay until the class ends
		self.email = f"new-device-{frappe.generate_hash(length=6)}@example.com"
		make_customer_with_login(self.email, "New Device")
		switch("New Login", 1)

	def tearDown(self):
		switch("New Login", 0)

	def test_the_first_login_ever_only_remembers_the_device(self):
		self.assertFalse(login_security.notify_if_new_device(self.email, IPHONE))
		self.assertEqual(get_sent(self.email, SUBJECT), [])

	def test_the_same_device_sends_nothing_even_after_a_browser_update(self):
		login_security.notify_if_new_device(self.email, IPHONE)
		self.assertFalse(login_security.notify_if_new_device(self.email, IPHONE_NEWER))
		self.assertEqual(get_sent(self.email, SUBJECT), [])

	def test_a_new_device_sends_the_email_with_device_time_and_no_ip(self):
		login_security.notify_if_new_device(self.email, IPHONE)
		self.assertTrue(login_security.notify_if_new_device(self.email, WINDOWS))
		(content,) = get_sent(self.email, SUBJECT)
		self.assertIn("Windows computer, Chrome", content)
		self.assertIn("Wasn't you?", content)
		self.assertIn("Reset my password", content)
		self.assertNotRegex(content, r"\d+\.\d+\.\d+\.\d+")
		# The same new device a second time is known
		self.assertFalse(login_security.notify_if_new_device(self.email, WINDOWS))

	def test_the_hook_sends_for_a_customer_but_never_for_staff_or_the_administrator(self):
		staff = "staff-login@example.com"
		frappe.get_doc(
			{
				"doctype": "User",
				"email": staff,
				"first_name": "Staff",
				"send_welcome_email": 0,
				"roles": [{"role": "System Manager"}],
			}
		).insert(ignore_permissions=True)
		self.assertFalse(login_security.is_customer_login(staff))
		self.assertFalse(login_security.is_customer_login("Administrator"))
		self.assertFalse(login_security.is_customer_login("Guest"))
		self.assertTrue(login_security.is_customer_login(self.email))

	def test_a_failure_in_the_check_never_blocks_the_login(self):
		with patch.object(login_security, "notify_if_new_device", side_effect=RuntimeError("boom")):
			login_security.check_new_device(frappe._dict(user=self.email))
		self.assertTrue(
			frappe.db.exists("Error Log", {"method": ["like", "New device check failed%"]})
			or frappe.db.exists("Error Log", {"error": ["like", "%boom%"]})
		)


class TestPasswordChangedEmail(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.email = f"pw-wrap-{frappe.generate_hash(length=6)}@example.com"
		make_customer_with_login(self.email, "Pw Wrap")
		switch("Password Changed", 1)

	def tearDown(self):
		frappe.set_user("Administrator")
		switch("Password Changed", 0)
		frappe.local.response.pop("http_status_code", None)

	def test_a_successful_change_sends_the_sensitive_notice(self):
		with patch("frappe.core.doctype.user.user.update_password", return_value="/portal"):
			frappe.set_user(self.email)
			result = login_security.update_password("A-Strong-Pass-123!")
		frappe.set_user("Administrator")
		self.assertEqual(result, "/portal")
		(content,) = get_sent(self.email, PASSWORD_CHANGED)
		self.assertIn("Wasn't you?", content)

	def test_a_refused_change_sends_nothing(self):
		def refuse(*args):
			frappe.local.response["http_status_code"] = 410
			return "Invalid key"

		with patch("frappe.core.doctype.user.user.update_password", side_effect=refuse):
			frappe.set_user(self.email)
			login_security.update_password("A-Strong-Pass-123!")
		frappe.set_user("Administrator")
		self.assertEqual(get_sent(self.email, PASSWORD_CHANGED), [])

	def test_a_failing_email_never_blocks_the_change(self):
		with patch("frappe.core.doctype.user.user.update_password", return_value="/portal"):
			frappe.set_user(self.email)
			get_doc = frappe.get_doc

			calls = []

			def fail_for_user(*args, **kwargs):
				if args and args[0] == "User" and not calls:
					calls.append(1)
					raise RuntimeError("mail down")
				return get_doc(*args, **kwargs)

			with patch.object(frappe, "get_doc", side_effect=fail_for_user):
				self.assertEqual(login_security.update_password("A-Strong-Pass-123!"), "/portal")

	def test_the_hook_points_at_the_wrapper(self):
		hooks = frappe.get_hooks("override_whitelisted_methods")
		self.assertEqual(
			hooks["frappe.core.doctype.user.user.update_password"][-1],
			"portal.services.login_security.update_password",
		)


class TestEmailLoginLink(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.email = f"link-login-{frappe.generate_hash(length=6)}@example.com"
		make_customer_with_login(self.email, "Link Login")
		frappe.cache.delete_value(f"{login_link.REDIRECT_KEY}:{self.email}")

	def test_the_setting_is_on_for_15_minutes(self):
		self.assertEqual(frappe.get_system_settings("login_with_email_link"), 1)
		self.assertEqual(frappe.get_system_settings("login_with_email_link_expiry"), 15)

	def test_the_answer_is_the_same_for_a_customer_a_stranger_and_staff(self):
		with patch("frappe.enqueue") as enqueue:
			answers = [
				login_link.send_login_link(email)
				for email in (self.email, "nobody-at-all@example.com", "Administrator", "")
			]
		self.assertEqual(answers, [{"sent": True}] * 4)
		self.assertEqual(enqueue.call_count, 1)
		self.assertEqual(enqueue.call_args.kwargs["email"], self.email)

	def test_the_endpoint_is_rate_limited_before_it_looks_the_email_up(self):
		self.assertTrue(hasattr(login_link.send_login_link, "__wrapped__"))
		source = open(login_link.__file__).read()
		self.assertLess(source.index("@rate_limit"), source.index("def send_login_link"))

	def test_only_a_path_on_this_site_is_remembered(self):
		for bad in ("//evil.example", "/\\evil.example", "https://evil.example", "portal", "/a\nb"):
			self.assertIsNone(login_link.get_safe_path(bad), bad)
		self.assertEqual(login_link.get_safe_path("/portal/schedule"), "/portal/schedule")

	def test_a_link_login_returns_the_customer_to_the_page_they_asked_for(self):
		login_link.remember_redirect(self.email, "/portal/account/payments")

		def log_in(key):
			frappe.set_user(self.email)
			frappe.local.response["type"] = "redirect"
			frappe.local.response["location"] = "/me"

		with patch("frappe.www.login.login_via_key", side_effect=log_in):
			login_link.login_via_key("key")
		frappe.set_user("Administrator")
		self.assertTrue(frappe.local.response["location"].endswith("/portal/account/payments"))

	def test_a_link_login_without_a_page_goes_to_the_portal_not_me(self):
		def log_in(key):
			frappe.set_user(self.email)
			frappe.local.response["location"] = "/me"

		with patch("frappe.www.login.login_via_key", side_effect=log_in):
			login_link.login_via_key("key")
		frappe.set_user("Administrator")
		self.assertTrue(frappe.local.response["location"].endswith("/portal"))

	def test_the_patch_is_safe_to_run_twice(self):
		from portal.patches import enable_email_login_link

		enable_email_login_link.execute()
		enable_email_login_link.execute()
		self.assertEqual(frappe.get_system_settings("login_with_email_link_expiry"), 15)

	def test_the_welcome_has_the_login_link_first_and_the_password_second(self):
		body = frappe.db.get_value("Email Template", "Welcome", "response_html")
		self.assertLess(body.index('get_button("Log in to my portal", login_url)'), body.index("{{ link }}"))
