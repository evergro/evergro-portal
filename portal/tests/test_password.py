import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import now_datetime, today
from frappe.utils.password import check_password

from portal.api.portal import update_password
from portal.services.password import TooManyTries, WeakPassword, WrongPassword
from portal.tests.utils import TEST_PASSWORD, make_customer_with_login, make_user_without_customer

STRONG_PASSWORD = "Lawn-Mower-Sunrise-42"


def add_session(user: str, sid: str) -> None:
	sessions = frappe.qb.DocType("Sessions")
	frappe.qb.into(sessions).columns(
		sessions.user, sessions.sid, sessions.lastupdate, sessions.status
	).insert(user, sid, now_datetime(), "Active").run()


def get_session_ids(user: str) -> list[str]:
	sessions = frappe.qb.DocType("Sessions")
	return frappe.qb.from_(sessions).select(sessions.sid).where(sessions.user == user).run(pluck=True)


def is_password(user: str, password: str) -> bool:
	try:
		check_password(user, password)
	except frappe.AuthenticationError:
		return False
	return True


class TestUpdatePassword(FrappeTestCase):
	user = "password-me@example.com"

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		make_customer_with_login(cls.user, "Password Customer", "Pam Word")

	def setUp(self):
		frappe.set_user("Administrator")
		frappe.utils.password.update_password(self.user, TEST_PASSWORD)
		self.clear_tracker()
		frappe.set_user(self.user)

	def tearDown(self):
		self.clear_tracker()
		frappe.set_user("Administrator")

	def clear_tracker(self):
		frappe.cache.hdel("login_failed_count", self.user)
		frappe.cache.hdel("login_failed_time", self.user)

	def test_the_new_password_works_and_the_old_one_does_not(self):
		update_password(old_password=TEST_PASSWORD, new_password=STRONG_PASSWORD)
		self.assertTrue(is_password(self.user, STRONG_PASSWORD))
		self.assertFalse(is_password(self.user, TEST_PASSWORD))
		self.assertEqual(str(frappe.db.get_value("User", self.user, "last_password_reset_date")), today())

	def test_a_wrong_current_password_is_refused_and_nothing_changes(self):
		with self.assertRaises(WrongPassword):
			update_password(old_password="Not-My-Password-1", new_password=STRONG_PASSWORD)
		self.assertTrue(is_password(self.user, TEST_PASSWORD))

	def test_a_weak_new_password_is_refused_and_nothing_changes(self):
		for weak in ("password", "abc123", "qwerty123"):
			with self.assertRaises(WeakPassword, msg=weak):
				update_password(old_password=TEST_PASSWORD, new_password=weak)
		self.assertTrue(is_password(self.user, TEST_PASSWORD))

	def test_the_weak_password_message_says_how_to_do_better(self):
		with self.assertRaises(WeakPassword) as raised:
			update_password(old_password=TEST_PASSWORD, new_password="password")
		self.assertTrue(str(raised.exception).startswith("Choose a stronger password. "))
		self.assertGreater(len(str(raised.exception)), len("Choose a stronger password. "))

	def test_an_empty_or_huge_new_password_is_refused(self):
		for bad in ("", "x" * 513):
			with self.assertRaises(WeakPassword):
				update_password(old_password=TEST_PASSWORD, new_password=bad)
		self.assertTrue(is_password(self.user, TEST_PASSWORD))

	def test_this_device_stays_logged_in_and_every_other_session_is_logged_out(self):
		frappe.set_user("Administrator")
		for sid in ("this-device", "other-phone", "other-laptop"):
			add_session(self.user, sid)
		frappe.set_user(self.user)
		frappe.session.sid = "this-device"
		update_password(old_password=TEST_PASSWORD, new_password=STRONG_PASSWORD)
		self.assertEqual(get_session_ids(self.user), ["this-device"])

	def test_too_many_wrong_passwords_lock_even_the_right_one_out(self):
		frappe.db.set_single_value("System Settings", "allow_consecutive_login_attempts", 2)
		# Like Frappe's login, the lock starts after more failures than the limit
		for _attempt in range(3):
			with self.assertRaises(WrongPassword):
				update_password(old_password="Not-My-Password-1", new_password=STRONG_PASSWORD)
		with self.assertRaises(TooManyTries):
			update_password(old_password=TEST_PASSWORD, new_password=STRONG_PASSWORD)
		self.assertTrue(is_password(self.user, TEST_PASSWORD))


class TestUpdatePasswordAccess(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def test_a_guest_is_refused(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			update_password(old_password="x", new_password=STRONG_PASSWORD)

	def test_a_user_without_a_customer_is_refused(self):
		make_user_without_customer("password-none@example.com")
		frappe.set_user("password-none@example.com")
		with self.assertRaises(frappe.PermissionError):
			update_password(old_password=TEST_PASSWORD, new_password=STRONG_PASSWORD)
