"""Each event that sends a WhatsApp template gives it every value it needs, so the message goes when the switch is on
(spec 061 Decision 39). Only the creation of the WhatsApp Message is patched: variable checks run as in production."""

from datetime import datetime
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, getdate

from portal.services import billing_events, notification_events, visit_changes, whatsapp
from portal.tests.utils import make_customer_with_login

EMAIL = "whatsapp-wiring@example.com"
NOON = datetime(2026, 12, 17, 12, 0, tzinfo=whatsapp.SOUTH_AFRICA)
CREATE = "portal.services.whatsapp.create_message"


class TestWhatsAppWiring(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = make_customer_with_login(EMAIL, "Wiring Tester")
		frappe.db.set_value("Customer", cls.customer, "mobile_no", "0821234567")

	def setUp(self):
		frappe.db.set_single_value("Evergro Portal Settings", "whatsapp_enabled", 1)
		frappe.db.set_single_value("Evergro Portal Settings", "portal_url", "https://portal.example.co.za")
		frappe.db.delete("Notification Log", {"document_name": ["like", "WIRE-%"]})

	def get_parameters(self, call) -> list[str]:
		with patch("portal.services.whatsapp.get_current_time", return_value=NOON), patch(CREATE) as create:
			call()
		create.assert_called_once()
		return create.call_args.args[2]

	def assert_complete(self, parameters: list[str], template: str) -> None:
		self.assertEqual(len(parameters), len(whatsapp.get_templates()[template]["variables"]), template)
		self.assertEqual(parameters[0], "Wiring")
		self.assertTrue(all(parameters), template)
		names = [row["name"] for row in whatsapp.get_templates()[template]["variables"]]
		if "link" in names:
			self.assertTrue(parameters[names.index("link")].startswith("http"), template)

	def test_the_visit_reminder_names_the_day_and_part_of_the_day(self):
		visit = frappe._dict(
			name="WIRE-VISIT",
			customer=self.customer,
			address=None,
			scheduled_date=add_days(getdate(), 1),
			window_start="13:00:00",
			window_end="15:00:00",
		)
		parameters = self.get_parameters(lambda: notification_events.send_visit_reminder(visit))
		self.assert_complete(parameters, "visit_tomorrow")
		self.assertEqual(parameters[2], "afternoon")

	def test_the_invoice_and_payment_messages_name_the_invoice_and_amount(self):
		invoice = frappe._dict(
			name="WIRE-INV", customer=self.customer, grand_total=850, due_date=getdate(), is_return=0
		)
		parameters = self.get_parameters(lambda: notification_events.send_invoice_issued(invoice))
		self.assert_complete(parameters, "payment_link")
		payment = frappe._dict(
			name="WIRE-PAY",
			party=self.customer,
			party_type="Customer",
			payment_type="Receive",
			paid_amount=850,
			references=[frappe._dict(reference_doctype="Sales Invoice", reference_name="WIRE-INV")],
		)
		parameters = self.get_parameters(lambda: notification_events.send_payment_received(payment))
		self.assert_complete(parameters, "payment_received")

	def test_a_failed_payment_names_the_invoice_and_amount(self):
		log = frappe._dict(
			name="WIRE-LOG",
			status="Failed",
			linked_doctype="Sales Invoice",
			linked_docname="WIRE-INV",
			customer_authorization="x",
			amount=850,
		)
		invoice = frappe._dict(name="WIRE-INV", customer=self.customer, grand_total=850)
		with patch.object(billing_events, "get_invoice", return_value=invoice):
			parameters = self.get_parameters(lambda: billing_events.send_payment_failed(log))
		self.assert_complete(parameters, "payment_failed")

	def test_a_quote_names_itself_and_links_to_the_portal(self):
		quotation = frappe._dict(name="WIRE-QTN", quotation_to="Customer", party_name=self.customer, items=[])
		parameters = self.get_parameters(lambda: billing_events.send_quote_sent(quotation))
		self.assert_complete(parameters, "quote_sent")

	def test_an_accepted_move_names_both_days_and_a_declined_one_sends_no_template(self):
		visit = frappe._dict(
			name="WIRE-MOVE",
			customer=self.customer,
			scheduled_date=getdate(),
			customer_request=visit_changes.ACCEPTED,
			rescheduled_to="WIRE-NEW",
			decline_reason="",
		)
		original = frappe.db.get_value

		def get_value(doctype, *args, **kwargs):
			if doctype == "Service Visit":
				return add_days(getdate(), 2)
			return original(doctype, *args, **kwargs)

		with patch.object(frappe.db, "get_value", side_effect=get_value):
			parameters = self.get_parameters(lambda: visit_changes.notify_reschedule_answered(visit))
		self.assert_complete(parameters, "visit_moved")
		visit.customer_request = "Declined"
		with patch("portal.services.whatsapp.get_current_time", return_value=NOON), patch(CREATE) as create:
			visit_changes.notify_reschedule_answered(visit)
		create.assert_not_called()

	def test_the_kinds_without_a_fitting_template_send_no_whatsapp(self):
		for kind in ("Visit Skipped", "Visit Day Changed", "Referral Reward", "Service Paused"):
			self.assertIsNone(whatsapp.get_template_for_kind(kind), kind)
