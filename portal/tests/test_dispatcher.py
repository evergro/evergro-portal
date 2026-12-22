"""The Dispatcher owns the visits and nothing else (spec 072)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from portal.api import staff as staff_api
from portal.services import visit_change_alerts, visit_changes
from portal.tests.dispatcher_utils import as_user, make_dispatcher
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import (
	make_address,
	make_plan,
	make_service_item,
	make_subscription,
	make_visit,
)

DISPATCHER = "dispatch-one@example.com"
CUSTOMER = "dispatch-customer@example.com"
SERVICE = "Dispatch Mowing"
PLAN = "Dispatch Weekly"


class TestDispatcher(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		make_dispatcher(DISPATCHER)
		cls.customer = make_customer_with_login(CUSTOMER, "Dispatch Customer")
		cls.address = make_address(cls.customer, "3 Dispatch Road")

	def setUp(self):
		self.visit = make_visit(self.customer, self.address, scheduled_date=add_days(nowdate(), 5))

	def can(self, doctype, ptype, user=DISPATCHER, doc=None):
		return frappe.has_permission(doctype, ptype, doc=doc, user=user)

	def test_reads_and_writes_visits_but_cannot_delete_or_create_them(self):
		for ptype in ("read", "write", "report"):
			self.assertTrue(self.can("Service Visit", ptype, doc=self.visit), ptype)
		for ptype in ("delete", "create"):
			self.assertFalse(self.can("Service Visit", ptype), ptype)

	def test_reads_what_opening_a_visit_needs(self):
		for doctype in ("Route Zone", "Customer", "Address"):
			self.assertTrue(self.can(doctype, "read"), doctype)
			self.assertFalse(self.can(doctype, "write"), doctype)
		for doctype in ("Employee", "Item"):
			self.assertTrue(self.can(doctype, "select"), doctype)
			self.assertFalse(self.can(doctype, "read"), doctype)

	def test_cannot_open_settings_or_money(self):
		for doctype in ("Evergro Portal Settings", "Subscription", "Sales Invoice", "System Settings"):
			self.assertFalse(self.can(doctype, "write"), doctype)
		for doctype in ("Evergro Portal Settings", "Sales Invoice", "Paystack Customer Authorization"):
			self.assertFalse(self.can(doctype, "read"), doctype)

	def test_gets_the_todo_of_a_skip_and_can_answer_a_move(self):
		self.assertIn(DISPATCHER, visit_change_alerts.get_accepting_users())
		visit_changes.skip(self.visit.name)
		filters = {"reference_name": self.visit.name, "allocated_to": DISPATCHER}
		self.assertTrue(frappe.db.exists("ToDo", filters))

	def test_moves_a_visit_in_desk(self):
		day = add_days(nowdate(), 9)
		with as_user(DISPATCHER):
			new_visit = staff_api.reschedule_visit(self.visit.name, str(day), "Rain")
		self.assertEqual(frappe.db.get_value("Service Visit", new_visit, "status"), "Upcoming")

	def test_moves_a_subscription_visit_and_keeps_its_budget(self):
		visit = self.make_subscription_visit()
		frappe.db.set_value("Subscription Plan", PLAN, "cost", 1600)
		with as_user(DISPATCHER):
			moved = staff_api.reschedule_visit(visit.name, str(add_days(nowdate(), 9)), "Rain")
		self.assertEqual(frappe.db.get_value("Service Visit", moved, "budgeted_hours"), 1.0)

	def test_saves_a_visit_whose_budget_was_never_worked_out(self):
		visit = self.make_subscription_visit()
		frappe.db.set_value("Service Visit", visit.name, "target_rate", 0)
		with as_user(DISPATCHER):
			doc = frappe.get_doc("Service Visit", visit.name)
			doc.arrival_time = "09:00"
			doc.save()
		self.assertEqual(doc.budgeted_hours, 1.0)

	def make_subscription_visit(self):
		make_service_item(SERVICE, target_rate=200)
		make_plan(PLAN, SERVICE, monthly_cost=800)
		frappe.db.set_value("Subscription Plan", PLAN, "cost", 800)
		subscription = make_subscription(self.customer, PLAN, service_address=self.address)
		return make_visit(
			self.customer,
			self.address,
			subscription=subscription,
			scheduled_date=add_days(nowdate(), 6),
		)

	def test_a_customer_gains_nothing(self):
		self.assertNotIn(CUSTOMER, visit_change_alerts.get_accepting_users())
		with as_user(CUSTOMER), self.assertRaises(frappe.PermissionError):
			staff_api.reschedule_visit(self.visit.name, str(add_days(nowdate(), 9)), "Rain")
		self.assertFalse(self.can("Route Zone", "read", user=CUSTOMER))

	def test_a_website_user_with_the_role_still_cannot_write(self):
		# The hook decides for customers, whatever role someone gives them
		user = frappe.get_doc("User", CUSTOMER)
		frappe.db.set_value("User", CUSTOMER, "user_type", "Website User")
		frappe.get_doc(
			{
				"doctype": "Has Role",
				"parent": user.name,
				"parenttype": "User",
				"parentfield": "roles",
				"role": "Dispatcher",
			}
		).db_insert()
		frappe.clear_cache(user=CUSTOMER)
		try:
			self.assertFalse(self.can("Service Visit", "write", user=CUSTOMER, doc=self.visit))
			self.assertNotIn(CUSTOMER, visit_change_alerts.get_accepting_users())
		finally:
			frappe.db.delete("Has Role", {"parent": CUSTOMER, "role": "Dispatcher"})
			frappe.clear_cache(user=CUSTOMER)
