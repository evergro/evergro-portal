"""A visit's tasks come from its subscription's plan (spec 056)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from portal.patches import seed_visit_tasks
from portal.services import visit_tasks
from portal.services.offer_pricing import ADD_ON_GROUP
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address, make_plan, make_service_item, make_subscription, make_visit

MOW = "Test Task Lawn"
WEED = "Test Task Weed Add-on"
GREEN = "Test Task GreenCare Add-on"
FIRST, SECOND, THIRD = "2027-03-02", "2027-03-09", "2027-03-16"


def set_tasks(item: str, tasks: list[str]) -> None:
	frappe.db.delete("Service Visit Task", {"parent": item, "parenttype": "Item"})
	doc = frappe.get_doc("Item", item)
	doc.set(visit_tasks.ITEM_FIELD, [{"task": task} for task in tasks])
	doc.save(ignore_permissions=True)


def make_add_on(item: str, tasks: list[str]) -> str:
	make_service_item(item, target_rate=200)
	frappe.db.set_value("Item", item, "item_group", ADD_ON_GROUP)
	set_tasks(item, tasks)
	return item


class TestVisitTasks(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = make_customer_with_login("visit-tasks@example.com", "Visit Tasks Customer")
		cls.address = make_address(cls.customer)
		make_service_item(MOW, target_rate=200)
		set_tasks(MOW, ["Mowing and edging", "Hard surface blowing"])
		make_add_on(WEED, ["Pavement weed control"])
		make_add_on(GREEN, ["Fertiliser and aeration"])
		cls.mow_plan = make_plan("Task lawn weekly", MOW, 800, 4)
		cls.weed_plan = make_plan("Task weed monthly", WEED, 60, 1)
		cls.green_plan = make_plan("Task green monthly", GREEN, 180, 1)

	def make_subscription(self, *extra_plans: str) -> str:
		name = make_subscription(self.customer, self.mow_plan, service_address=self.address)
		subscription = frappe.get_doc("Subscription", name)
		for plan in extra_plans:
			subscription.append("plans", {"plan": plan, "qty": 1})
		subscription.save(ignore_permissions=True)
		return name

	def tasks_of(self, visit) -> list[str]:
		return [row.task for row in frappe.get_doc("Service Visit", visit.name).tasks]

	def test_a_plan_without_the_weed_add_on_gets_no_weed_task(self):
		visit = make_visit(
			self.customer, self.address, subscription=self.make_subscription(), scheduled_date=FIRST
		)
		self.assertEqual(self.tasks_of(visit), ["Mowing and edging", "Hard surface blowing"])

	def test_a_plan_with_the_weed_add_on_gets_its_task(self):
		subscription = self.make_subscription(self.weed_plan)
		visit = make_visit(self.customer, self.address, subscription=subscription, scheduled_date=FIRST)
		self.assertIn("Pavement weed control", self.tasks_of(visit))

	def test_a_monthly_row_goes_only_on_the_first_live_visit_of_the_month(self):
		subscription = self.make_subscription(self.green_plan)
		first = make_visit(self.customer, self.address, subscription=subscription, scheduled_date=FIRST)
		second = make_visit(self.customer, self.address, subscription=subscription, scheduled_date=SECOND)
		self.assertIn("Fertiliser and aeration", self.tasks_of(first))
		self.assertNotIn("Fertiliser and aeration", self.tasks_of(second))

	def test_a_skipped_first_visit_hands_the_monthly_task_to_the_next(self):
		subscription = self.make_subscription(self.green_plan)
		first = make_visit(self.customer, self.address, subscription=subscription, scheduled_date=FIRST)
		first.update({"status": "Skipped", "reason": "Customer away"}).save(ignore_permissions=True)
		second = make_visit(self.customer, self.address, subscription=subscription, scheduled_date=SECOND)
		self.assertIn("Fertiliser and aeration", self.tasks_of(second))

	def test_a_visit_made_with_tasks_keeps_them(self):
		visit = make_visit(
			self.customer,
			self.address,
			subscription=self.make_subscription(),
			scheduled_date=FIRST,
			tasks=[{"task": "Only this"}],
		)
		self.assertEqual(self.tasks_of(visit), ["Only this"])

	def test_the_seed_patch_twice_leaves_one_copy_and_keeps_staffs_edits(self):
		item = make_service_item("SVC-PAVE", target_rate=200)
		set_tasks(item, [])
		seed_visit_tasks.execute()
		seed_visit_tasks.execute()
		self.assertEqual(visit_tasks.get_item_tasks(item), ["Hard surface blowing"])
		set_tasks(item, ["Blow the drive"])
		seed_visit_tasks.execute()
		self.assertEqual(visit_tasks.get_item_tasks(item), ["Blow the drive"])

	def test_a_changed_plan_changes_future_upcoming_visits_only(self):
		subscription = self.make_subscription(self.weed_plan)
		done = make_visit(self.customer, self.address, subscription=subscription, scheduled_date=FIRST)
		future = make_visit(
			self.customer, self.address, subscription=subscription, scheduled_date="2027-04-06"
		)
		done.update({"status": "Completed"}).save(ignore_permissions=True)
		past = make_visit(
			self.customer, self.address, subscription=subscription, scheduled_date=add_days(nowdate(), -3)
		)
		doc = frappe.get_doc("Subscription", subscription)
		doc.plans = [row for row in doc.plans if row.plan != self.weed_plan]
		doc.status = "Active"
		doc.save(ignore_permissions=True)
		self.assertNotIn("Pavement weed control", self.tasks_of(future))
		self.assertIn("Pavement weed control", self.tasks_of(done))
		self.assertIn("Pavement weed control", self.tasks_of(past))
