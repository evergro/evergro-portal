"""Spec 064 Phase 3: an unpaid sign-up is reminded once, then cancelled, and only when nothing is at stake."""

import json
from unittest.mock import patch

import frappe
import requests
from frappe.utils import add_days, add_to_date, now_datetime, nowdate

from portal.api import portal as portal_api
from portal.services import offers, plan_access, shipped_records, sign_up_chase, sign_up_lock
from portal.services.customer import get_customers_for_session
from portal.tests.payment_utils import VERIFY, FakePaystack, make_card, pay_invoice, receive_money
from portal.tests.test_offer_flow import make_question
from portal.tests.test_offer_sign_up import EMAIL, SignUpCase

SETTINGS = "Evergro Portal Settings"
LOG = "Paystack Payment Log"
KIND = "Sign-up Reminder"


class ChaseCase(SignUpCase):
	def setUp(self):
		super().setUp()
		frappe.db.set_value("Item", "PKG-PREMIUM", "custom_target_hourly_rate", 200)
		if not frappe.db.exists("Notification Type", KIND):
			frappe.get_doc({"doctype": "Notification Type", "__newname": KIND, "type_name": KIND}).insert(
				ignore_permissions=True
			)
		self.set_days(on=1, reminder=1, cancel=3)
		# The clean-up is once-off work: a Sales Order beside the plan
		campaign = frappe.get_doc("Campaign", offers.find_campaign_name(self.slug))
		campaign.append("custom_questions", make_question("lastcut", "long", "Add add-on", "SRV-CLEANUP"))
		user = frappe.session.user
		frappe.set_user("Administrator")
		campaign.save(ignore_permissions=True)
		frappe.set_user(user)
		self.paystack = FakePaystack()
		self.patch(VERIFY, self.paystack.verify)
		# The job commits between customers; a test must be able to roll back
		self.patch("frappe.db.commit", lambda *args, **kwargs: None)

	def patch(self, target, replacement):
		patcher = patch(target, replacement)
		patcher.start()
		self.addCleanup(patcher.stop)

	def set_days(self, on, reminder, cancel):
		for field, value in (
			("chase_unpaid_sign_ups", on),
			("sign_up_reminder_days", reminder),
			("sign_up_cancel_days", cancel),
		):
			frappe.db.set_single_value(SETTINGS, field, value)

	def make_sign_up(self, **selection) -> dict:
		result = self.sign_up(selection=self.selection(**selection))
		frappe.set_user("Administrator")
		# Only this sign-up is looked at, whatever else the site holds
		frappe.db.set_value(
			"Customer", {"name": ["!=", result["customer"]]}, sign_up_lock.FLAG, 0, update_modified=False
		)
		return result

	def age(self, result: dict, days: int) -> None:
		"""Everything the sign-up made, `days` old, and its reminder sent long enough ago."""
		moment = add_to_date(now_datetime(), days=-days)
		frappe.db.set_value("Subscription", result["subscription"], "creation", moment, update_modified=False)
		for name in frappe.get_all("Sales Order", {"customer": result["customer"]}, pluck="name"):
			frappe.db.set_value("Sales Order", name, "creation", moment, update_modified=False)
		for name in self.get_reminders(result):
			frappe.db.set_value("Notification Log", name, "creation", moment, update_modified=False)
		for name in frappe.get_all(LOG, {"linked_docname": ["in", self.get_documents(result)]}, pluck="name"):
			frappe.db.set_value(LOG, name, "modified", moment, update_modified=False)

	def get_documents(self, result: dict) -> list[str]:
		customer = result["customer"]
		return [customer, *frappe.get_all("Sales Invoice", {"customer": customer}, pluck="name")]

	def get_reminders(self, result: dict) -> list[str]:
		return frappe.get_all(
			"Notification Log", {"type": KIND, "document_name": result["subscription"]}, pluck="name"
		)

	def run_after(self, result: dict, days: int) -> None:
		self.age(result, days)
		sign_up_chase.chase_unpaid_sign_ups()

	def remind_then_cancel(self, result: dict) -> None:
		self.run_after(result, 1)
		self.run_after(result, 4)

	def is_disabled(self, result: dict) -> bool:
		return bool(frappe.db.get_value("Customer", result["customer"], "disabled"))

	def make_log(self, doctype: str, name: str, status: str = "Pending", **values) -> str:
		log = frappe.get_doc(
			{
				"doctype": LOG,
				"company": frappe.defaults.get_global_default("company"),
				"linked_doctype": doctype,
				"linked_docname": name,
				"amount": 1,
				"currency": "ZAR",
				"status": status,
				**values,
			}
		).insert(ignore_permissions=True)
		moment = add_to_date(now_datetime(), days=-2)
		frappe.db.set_value(LOG, log.name, "modified", moment, update_modified=False)
		return log.name


class TestSwitch(ChaseCase):
	def test_off_does_nothing_and_so_does_zero_days(self):
		result = self.make_sign_up()
		self.set_days(on=0, reminder=1, cancel=3)
		self.run_after(result, 30)
		self.set_days(on=1, reminder=0, cancel=0)
		self.run_after(result, 30)
		self.assertEqual(self.get_reminders(result), [])
		self.assertFalse(self.is_disabled(result))

	def test_a_site_without_the_fields_reads_as_off(self):
		frappe.db.delete("Singles", {"doctype": SETTINGS, "field": "chase_unpaid_sign_ups"})
		self.assertFalse(sign_up_chase.get_settings().is_on)


class TestReminder(ChaseCase):
	def test_one_reminder_after_a_day_however_often_the_job_runs(self):
		result = self.make_sign_up()
		sign_up_chase.chase_unpaid_sign_ups()
		self.assertEqual(self.get_reminders(result), [])
		self.run_after(result, 1)
		self.run_after(result, 2)
		self.assertEqual(len(self.get_reminders(result)), 1)
		body = frappe.db.get_value("Notification Log", self.get_reminders(result)[0], "email_content")
		self.assertIn("no visit to your yard is booked yet", body)
		self.assertIn("or we cancel the sign-up", body)

	def test_the_shipped_email_is_off(self):
		row = next(row for row in shipped_records.get_rows("notification.json") if row["name"] == KIND)
		self.assertEqual((row["enabled"], row["document_type"]), (0, "Notification Log"))
		json.dumps(row)

	def test_switched_on_over_an_old_sign_up_it_reminds_and_does_not_cancel(self):
		result = self.make_sign_up()
		self.run_after(result, 40)
		self.assertEqual(len(self.get_reminders(result)), 1)
		sign_up_chase.chase_unpaid_sign_ups()
		self.assertFalse(self.is_disabled(result))


class TestCancel(ChaseCase):
	def test_after_three_days_the_plan_is_cancelled_and_the_customer_disabled(self):
		result = self.make_sign_up()
		self.remind_then_cancel(result)
		self.assertTrue(self.is_disabled(result))
		self.assertEqual(frappe.db.get_value("Subscription", result["subscription"], "status"), "Cancelled")
		self.assertTrue(sign_up_chase.is_cancelled(result["customer"]))
		# Running again changes nothing, and nothing was deleted
		sign_up_chase.chase_unpaid_sign_ups()
		self.assertEqual(
			frappe.db.count("Comment", {"reference_name": result["customer"], "subject": sign_up_chase.MARK}),
			1,
		)
		self.assertTrue(frappe.db.exists("Customer", result["customer"]))

	def test_the_unpaid_first_invoice_and_the_once_off_order_are_cancelled(self):
		result = self.make_sign_up(payment="month", add_ons=["SRV-CLEANUP"], answers={"lastcut": "long"})
		order = frappe.db.get_value("Sales Order", {"customer": result["customer"]})
		self.assertTrue(order)
		self.remind_then_cancel(result)
		self.assertEqual(frappe.db.get_value("Sales Invoice", result["invoice"], "docstatus"), 2)
		self.assertEqual(frappe.db.get_value("Sales Order", order, "docstatus"), 2)
		self.assertTrue(self.is_disabled(result))

	def make_reminded(self, **selection) -> dict:
		"""Reminded first, so only the check before the cancel stands between the sign-up and the cancel."""
		result = self.make_sign_up(**selection)
		self.run_after(result, 1)
		self.assertEqual(len(self.get_reminders(result)), 1)
		return result

	def assert_left_alone(self, result: dict) -> None:
		self.run_after(result, 4)
		self.assertFalse(self.is_disabled(result))
		self.assertNotEqual(
			frappe.db.get_value("Subscription", result["subscription"], "status"), "Cancelled"
		)

	def test_money_on_the_way_is_never_cancelled(self):
		result = self.make_reminded()
		for status in ("Processed", "Needs Attention", "Completed"):
			log = self.make_log("Customer", result["customer"], status)
			self.assert_left_alone(result)
			frappe.db.delete(LOG, {"name": log})

	def test_a_link_paystack_is_processing_or_has_paid_is_not_cancelled(self):
		result = self.make_reminded()
		log = self.make_log("Customer", result["customer"])
		for status in ("success", "ongoing"):
			self.paystack.record(log, status, 1, {})
			self.assert_left_alone(result)

	def test_a_card_charge_in_flight_is_not_cancelled(self):
		result = self.make_reminded()
		card = make_card(result["customer"])
		self.make_log("Customer", result["customer"], customer_authorization=card)
		# The saved card itself also blocks; take it away to see the charge does on its own
		frappe.db.delete("Paystack Customer Authorization", {"name": card})
		self.assert_left_alone(result)

	def test_an_unanswered_paystack_is_uncertain_so_nothing_is_cancelled(self):
		result = self.make_reminded()
		self.make_log("Customer", result["customer"])

		def fail(company, reference):
			raise requests.ConnectionError("down")

		with patch(VERIFY, fail):
			self.assert_left_alone(result)

	def test_a_saved_card_or_a_partly_paid_invoice_is_not_cancelled(self):
		result = self.make_reminded(payment="month")
		pay_invoice(result["invoice"], 100)
		sign_up_lock.mark_unpaid(result["customer"])
		self.assert_left_alone(result)

	def test_staff_work_is_left_for_staff_with_one_todo(self):
		agent = "Administrator"
		frappe.db.set_single_value(SETTINGS, "quote_follow_up_agent", agent)
		result = self.make_reminded()
		address = frappe.db.get_value("Subscription", result["subscription"], "custom_service_address")
		frappe.get_doc(
			{
				"doctype": "Service Visit",
				"customer": result["customer"],
				"address": address,
				"scheduled_date": nowdate(),
				"status": "Completed",
			}
		).insert(ignore_permissions=True)
		self.assert_left_alone(result)
		sign_up_chase.chase_unpaid_sign_ups()
		self.assertEqual(frappe.db.count("ToDo", {"reference_name": result["customer"]}), 1)

	def test_an_order_or_a_second_plan_staff_made_blocks_it(self):
		result = self.make_reminded(payment="month", add_ons=["SRV-CLEANUP"], answers={"lastcut": "long"})
		order = frappe.db.get_value("Sales Order", {"customer": result["customer"]})
		frappe.db.set_value("Sales Order", order, "owner", EMAIL, update_modified=False)
		self.assert_left_alone(result)

	def test_one_failing_customer_does_not_stop_the_next(self):
		result = self.make_sign_up()
		broken = frappe.db.get_value("Customer", {"name": ["!=", result["customer"]]})
		frappe.db.set_value("Customer", broken, {sign_up_lock.FLAG: 1, "disabled": 0})
		real = sign_up_chase.chase

		def chase(customer, settings, due):
			if customer == broken:
				raise ValueError("broken record")
			real(customer, settings, due)

		with patch.object(sign_up_chase, "chase", chase):
			self.remind_then_cancel(result)
		self.assertTrue(self.is_disabled(result))


class TestAfterTheCancel(ChaseCase):
	def cancel(self, **selection) -> dict:
		frappe.db.set_single_value(SETTINGS, "quote_follow_up_agent", "Administrator")
		result = self.make_sign_up(**selection)
		self.remind_then_cancel(result)
		self.assertTrue(self.is_disabled(result))
		return result

	def test_a_late_payment_is_booked_and_staff_are_told(self):
		result = self.cancel()
		company = frappe.db.get_value("Subscription", result["subscription"], "company")
		receive_money(result["customer"], 1, company)
		self.assertFalse(self.is_disabled(result))
		self.assertFalse(sign_up_lock.is_sign_up_unpaid(result["customer"]))
		self.assertEqual(frappe.db.count("ToDo", {"reference_name": result["customer"]}), 1)

	def test_money_only_the_log_holds_enables_the_customer_at_the_next_run(self):
		frappe.db.set_single_value(SETTINGS, "quote_follow_up_agent", "Administrator")
		result = self.make_sign_up()
		log = self.make_log("Customer", result["customer"])
		self.remind_then_cancel(result)
		self.assertTrue(self.is_disabled(result))
		# Paystack took the money after all, and nothing could be booked
		frappe.db.set_value(LOG, log, {"status": "Processed", "amount_paid": 1})
		self.set_days(on=0, reminder=1, cancel=3)
		sign_up_chase.chase_unpaid_sign_ups()
		self.assertFalse(self.is_disabled(result))
		self.assertEqual(frappe.db.count("ToDo", {"reference_name": result["customer"]}), 1)

	def test_the_same_email_is_refused_by_the_offer_and_logging_in_offers_start_again(self):
		result = self.cancel(add_ons=["SRV-CLEANUP"], answers={"lastcut": "long"})
		frappe.set_user("Guest")
		with self.assertRaisesRegex(frappe.ValidationError, "please log in"):
			self.sign_up()
		frappe.set_user(EMAIL)
		self.assertEqual(get_customers_for_session(), [result["customer"]])
		self.assertTrue(portal_api.get_finish_sign_up()["isCancelled"])
		with self.assertRaises(sign_up_lock.SignUpUnpaid):
			portal_api.get_home()
		with self.assertRaises(frappe.ValidationError):
			portal_api.start_card_update()

		portal_api.restart_sign_up()
		self.assertFalse(portal_api.get_finish_sign_up()["isCancelled"])
		frappe.set_user("Administrator")
		self.assertFalse(self.is_disabled(result))
		plans = frappe.get_all(
			"Subscription", {"party": result["customer"], "status": ["!=", "Cancelled"]}, ["start_date"]
		)
		self.assertEqual(len(plans), 1)
		self.assertGreater(plans[0].start_date, frappe.utils.getdate(add_days(nowdate(), 0)))
		self.assertEqual(frappe.db.count("Sales Order", {"customer": result["customer"], "docstatus": 1}), 1)
		frappe.set_user(EMAIL)
		with self.assertRaises(frappe.ValidationError):
			portal_api.restart_sign_up()

	def test_starting_again_bills_the_price_first_agreed(self):
		result = self.make_sign_up()
		old = frappe.get_doc("Subscription", result["subscription"])
		self.remind_then_cancel(result)
		frappe.set_user(EMAIL)
		portal_api.restart_sign_up()
		frappe.set_user("Administrator")
		new = frappe.get_last_doc("Subscription", {"party": result["customer"]})
		self.assertNotEqual(new.name, old.name)
		self.assertEqual(plan_access.get_monthly_price(new), plan_access.get_monthly_price(old))
		self.assertGreater(plan_access.get_monthly_price(new), 0)

	def test_a_customer_staff_disabled_cannot_start_again(self):
		result = self.make_sign_up()
		frappe.db.set_value("Customer", result["customer"], "disabled", 1)
		frappe.set_user(EMAIL)
		self.assertEqual(get_customers_for_session(), [])
