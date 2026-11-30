import frappe
from frappe.tests.utils import FrappeTestCase

from portal.services.rollout import ACTIVE, INVITED, NO_EMAIL, READY, get_rollout_rows
from portal.tests.rollout_utils import link_login, make_customer


def get_status(customer: str) -> str:
	return get_rollout_rows([customer])[0]["status"]


class TestRolloutStatus(FrappeTestCase):
	def test_a_customer_with_no_email_has_no_email(self):
		customer = make_customer("Rollout Nomail", mobile_no="0825550001")
		self.assertEqual(get_status(customer), NO_EMAIL)

	def test_a_badly_typed_email_counts_as_no_email(self):
		customer = make_customer("Rollout Typo")
		contact = frappe.get_doc("Customer", customer).customer_primary_contact
		frappe.db.set_value("Contact", contact, "email_id", "not an email")
		self.assertEqual(get_status(customer), NO_EMAIL)

	def test_a_customer_with_an_email_and_no_login_is_ready(self):
		customer = make_customer("Rollout Ready", "rollout-ready@example.com")
		self.assertEqual(get_status(customer), READY)

	def test_a_login_that_never_logged_in_is_invited(self):
		customer = make_customer("Rollout Invited", "rollout-invited@example.com")
		link_login(customer, "rollout-invited@example.com")
		self.assertEqual(get_status(customer), INVITED)

	def test_a_login_that_logged_in_is_active(self):
		customer = make_customer("Rollout Active")
		link_login(customer, "rollout-active@example.com", has_logged_in=True)
		self.assertEqual(get_status(customer), ACTIVE)

	def test_one_active_login_among_two_makes_the_customer_active(self):
		customer = make_customer("Rollout Two")
		link_login(customer, "rollout-two-a@example.com")
		link_login(customer, "rollout-two-b@example.com", has_logged_in=True)
		self.assertEqual(get_status(customer), ACTIVE)

	def test_a_disabled_customer_is_left_out(self):
		customer = make_customer("Rollout Disabled", "rollout-disabled@example.com")
		frappe.db.set_value("Customer", customer, "disabled", 1)
		self.assertEqual(get_rollout_rows([customer]), [])

	def test_the_row_has_the_email_and_mobile_for_staff(self):
		customer = make_customer("Rollout Row", "rollout-row@example.com", "0825550002")
		row = get_rollout_rows([customer])[0]
		self.assertEqual((row["email"], row["mobile_no"]), ("rollout-row@example.com", "0825550002"))

	def test_subscribers_only_leaves_out_a_customer_without_a_subscription(self):
		customer = make_customer("Rollout Nosub", "rollout-nosub@example.com")
		self.assertEqual(get_rollout_rows([customer], subscribers_only=True), [])
		self.assertEqual(len(get_rollout_rows([customer])), 1)

	def test_the_card_code_is_never_read(self):
		import inspect

		from portal.services import rollout

		self.assertNotIn("authorization_code", inspect.getsource(rollout))
