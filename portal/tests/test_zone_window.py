"""A Route Zone's time window reaches its visits, and never writes over a time (spec 072)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from portal.services import visit_changes
from portal.services.serializers import format_time
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address, make_visit

ZONE = "Window Test Zone"


def make_zone(name: str, **values):
	return frappe.get_doc(
		{"doctype": "Route Zone", "zone_name": name, "weekday": "Tuesday", **values}
	).insert()


def window_of(visit: str) -> tuple:
	values = frappe.db.get_value("Service Visit", visit, ["window_start", "window_end"])
	return tuple(format_time(value) for value in values)


class TestZoneWindow(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = make_customer_with_login("window-customer@example.com", "Window Customer")

	def setUp(self):
		frappe.db.delete("Service Visit", {"customer": self.customer})
		frappe.db.delete("Route Zone", {"name": ["like", f"{ZONE}%"]})
		self.zone = make_zone(ZONE)
		# A zone that was there before the fields: no window
		self.zone.db_set({"default_window_start": None, "default_window_end": None})
		self.zone.reload()
		self.address = self.make_zone_address(ZONE)

	def make_zone_address(self, zone: str | None) -> str:
		address = make_address(self.customer, f"{zone} Road")
		frappe.db.set_value("Address", address, "custom_route_zone", zone)
		return address

	def visit(self, days: int = 3, address: str | None = None, **values) -> str:
		day = add_days(nowdate(), days)
		return make_visit(self.customer, address or self.address, scheduled_date=day, **values).name

	def set_window(self, start, end) -> None:
		self.zone.reload()
		self.zone.update({"default_window_start": start, "default_window_end": end})
		self.zone.save()

	def test_a_new_zone_starts_with_the_morning_and_an_old_one_stays_blank(self):
		new = make_zone(f"{ZONE} New")
		values = (new.default_window_start, new.default_window_end)
		self.assertEqual([format_time(value) for value in values], ["08:00", "12:00"])
		self.zone.capacity_per_day = 4
		self.zone.save()
		self.zone.reload()
		self.assertIsNone(self.zone.default_window_start)

	def test_a_zone_keeps_the_window_it_is_made_with(self):
		new = make_zone(f"{ZONE} Noon", default_window_start="13:00", default_window_end="16:00")
		self.assertEqual(format_time(new.default_window_start), "13:00")

	def test_one_time_alone_or_a_wrong_order_is_refused(self):
		for start, end in (("08:00", None), (None, "12:00"), ("12:00", "08:00"), ("08:00", "08:00")):
			with self.subTest(start=start, end=end), self.assertRaises(frappe.ValidationError):
				self.set_window(start, end)

	def test_a_new_visit_copies_the_window(self):
		self.set_window("09:00", "11:00")
		self.assertEqual(window_of(self.visit()), ("09:00", "11:00"))

	def test_a_visit_with_a_time_keeps_it(self):
		self.set_window("09:00", "11:00")
		self.assertEqual(window_of(self.visit(window_start="14:00", window_end="15:00")), ("14:00", "15:00"))

	def test_without_a_zone_window_or_zone_a_visit_has_no_time(self):
		self.assertEqual(window_of(self.visit()), (None, None))
		self.assertEqual(window_of(self.visit(address=self.make_zone_address(None))), (None, None))

	def test_setting_the_window_fills_only_upcoming_visits_with_no_time(self):
		empty = self.visit()
		by_hand = self.visit(10, window_start="14:00", window_end="15:00")
		half = self.visit(17, window_start="14:00")
		past = self.visit(-3)
		done = self.visit(0, status="Completed")
		self.set_window("09:00", "11:00")
		self.assertEqual(window_of(empty), ("09:00", "11:00"))
		self.assertEqual(window_of(by_hand), ("14:00", "15:00"))
		self.assertEqual(window_of(half), ("14:00", None))
		self.assertEqual(window_of(past), (None, None))
		self.assertEqual(window_of(done), (None, None))
		# Changing it again moves no time a customer was already told
		self.set_window("10:00", "12:00")
		self.assertEqual(window_of(empty), ("09:00", "11:00"))

	def test_a_moved_visit_keeps_its_time_or_takes_the_zone_window(self):
		timed = self.visit(3, window_start="14:00", window_end="15:00")
		moved = visit_changes.reschedule(timed, add_days(nowdate(), 8), "Rain")
		self.assertEqual(window_of(moved), ("14:00", "15:00"))
		untimed = self.visit(20)
		self.set_window("09:00", "11:00")
		frappe.db.set_value("Service Visit", untimed, {"window_start": None, "window_end": None})
		moved = visit_changes.reschedule(untimed, add_days(nowdate(), 27), "Rain")
		self.assertEqual(window_of(moved), ("09:00", "11:00"))
		# The old record is history
		self.assertEqual(window_of(untimed), (None, None))
