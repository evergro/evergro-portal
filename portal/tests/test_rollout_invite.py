import frappe
from frappe.tests.utils import FrappeTestCase

from portal.services import rollout
from portal.services.rollout import (
	OUTCOME_ALREADY_ACTIVE,
	OUTCOME_ALREADY_INVITED,
	OUTCOME_FAILED,
	OUTCOME_INVITED,
	OUTCOME_LINKED,
	OUTCOME_NO_EMAIL,
	OUTCOME_NOT_FOUND,
	OUTCOME_SENT_AGAIN,
	invite_customers,
)
from portal.tests.rollout_utils import link_login, make_customer
from portal.tests.utils import make_user


def get_queued_mail(email: str) -> list[dict]:
	return frappe.get_all(
		"Email Queue Recipient",
		filters={"recipient": email},
		fields=["parent"],
	)


def get_queued_message(email: str) -> str:
	parent = get_queued_mail(email)[0].parent
	return frappe.db.get_value("Email Queue", parent, "message")


class TestRolloutInvite(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")

	def test_a_ready_customer_gets_a_login_and_one_email_with_the_password_link(self):
		email = "invite-one@example.com"
		customer = make_customer("Invite One", email)
		result = invite_customers([customer])
		self.assertEqual(result, [{"customer": customer, "outcome": OUTCOME_INVITED}])
		user = frappe.get_doc("User", email)
		self.assertEqual(user.user_type, "Website User")
		self.assertIn("Customer", [row.role for row in user.roles])
		self.assertTrue(frappe.db.exists("Portal User", {"parent": customer, "user": email}))
		self.assertEqual(len(get_queued_mail(email)), 1)
		message = get_queued_message(email)
		self.assertIn("update-password?key=", message)
		# The invite has no card step (spec 068)
		self.assertNotIn(rollout.CARD_PATH, message)

	def test_the_invite_is_a_communication_without_the_set_password_link(self):
		email = "invite-comm@example.com"
		customer = make_customer("Invite Comm", email)
		invite_customers([customer])
		queued = frappe.get_last_doc("Email Queue", {"reference_name": customer})
		communication = frappe.get_doc("Communication", queued.communication)
		self.assertEqual(
			(communication.reference_doctype, communication.reference_name), ("Customer", customer)
		)
		self.assertEqual(communication.sent_or_received, "Sent")
		self.assertIn("update-password?key=", queued.message)
		self.assertNotIn("update-password", communication.content)
		self.assertIn("Set my password", communication.content)
		self.assertEqual(queued.redact_message_after_send, 1)

	def test_a_second_call_changes_and_queues_nothing(self):
		email = "invite-twice@example.com"
		customer = make_customer("Invite Twice", email)
		invite_customers([customer])
		result = invite_customers([customer])
		self.assertEqual(result[0]["outcome"], OUTCOME_ALREADY_INVITED)
		self.assertEqual(len(get_queued_mail(email)), 1)
		self.assertEqual(frappe.db.count("Portal User", {"parent": customer}), 1)

	def test_resend_queues_one_more_for_an_invited_customer(self):
		email = "invite-resend@example.com"
		customer = make_customer("Invite Resend", email)
		invite_customers([customer])
		result = invite_customers([customer], resend=True)
		self.assertEqual(result[0]["outcome"], OUTCOME_SENT_AGAIN)
		self.assertEqual(len(get_queued_mail(email)), 2)

	def test_resend_does_nothing_for_a_customer_who_is_not_invited(self):
		customer = make_customer("Invite Resend Ready", "invite-resend-ready@example.com")
		frappe.db.set_value("Customer", customer, "disabled", 0)
		result = invite_customers([customer], resend=True)
		self.assertEqual(result[0]["outcome"], OUTCOME_INVITED)
		self.assertEqual(len(get_queued_mail("invite-resend-ready@example.com")), 1)

	def test_an_active_customer_is_not_mailed(self):
		email = "invite-active@example.com"
		customer = make_customer("Invite Active", email)
		link_login(customer, email, has_logged_in=True)
		result = invite_customers([customer], resend=True)
		self.assertEqual(result[0]["outcome"], OUTCOME_ALREADY_ACTIVE)
		self.assertEqual(get_queued_mail(email), [])

	def test_an_existing_login_that_has_logged_in_is_linked_without_mail(self):
		email = "invite-existing@example.com"
		make_user(email)
		frappe.db.set_value("User", email, "last_login", frappe.utils.now())
		customer = make_customer("Invite Existing", email)
		result = invite_customers([customer])
		self.assertEqual(result[0]["outcome"], OUTCOME_LINKED)
		self.assertTrue(frappe.db.exists("Portal User", {"parent": customer, "user": email}))
		self.assertEqual(get_queued_mail(email), [])

	def test_two_customers_with_one_email_get_one_mail(self):
		email = "invite-shared@example.com"
		first = make_customer("Invite Shared A", email)
		second = make_customer("Invite Shared B", email)
		result = invite_customers([first, second])
		self.assertEqual([row["outcome"] for row in result], [OUTCOME_INVITED, OUTCOME_LINKED])
		self.assertEqual(len(get_queued_mail(email)), 1)

	def test_no_email_and_unknown_customers_are_reported(self):
		customer = make_customer("Invite Nomail")
		result = invite_customers([customer, "No Such Customer"])
		self.assertEqual([row["outcome"] for row in result], [OUTCOME_NO_EMAIL, OUTCOME_NOT_FOUND])

	def test_a_failing_customer_does_not_stop_the_others(self):
		bad = make_customer("Invite Bad", "invite-bad@example.com")
		good = make_customer("Invite Good", "invite-good@example.com")
		make_user("invite-bad@example.com")
		frappe.db.set_value("User", "invite-bad@example.com", "enabled", 0)
		result = invite_customers([bad, good])
		self.assertEqual([row["outcome"] for row in result], [OUTCOME_FAILED, OUTCOME_INVITED])
		self.assertEqual(get_queued_mail("invite-bad@example.com"), [])
		self.assertEqual(len(get_queued_mail("invite-good@example.com")), 1)

	def test_a_user_who_is_not_a_system_manager_is_refused(self):
		customer = make_customer("Invite Refused", "invite-refused@example.com")
		frappe.set_user(make_user("invite-plain@example.com"))
		# Frappe skips role checks while flags.in_test is set
		self.addCleanup(setattr, frappe.flags, "in_test", True)
		frappe.flags.in_test = False
		with self.assertRaises(frappe.PermissionError):
			invite_customers([customer])
