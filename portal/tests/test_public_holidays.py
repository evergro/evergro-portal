"""Public holidays are never offered as a service day (spec 048 Decisions 8 and 9)."""

from datetime import date
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import getdate

from portal.services import public_holidays, route_zones, visit_changes
from portal.tests.test_route_zones import make_zone


class TestSouthAfricanHolidays(FrappeTestCase):
	def test_2026_has_easter_and_the_sunday_rule(self):
		days = public_holidays.get_south_african_holidays(2026)
		self.assertEqual(days[date(2026, 4, 3)], "Good Friday")
		self.assertEqual(days[date(2026, 4, 6)], "Family Day")
		# 9 August 2026 is a Sunday, so the Monday is off
		self.assertEqual(days[date(2026, 8, 10)], "National Women's Day (observed)")
		self.assertIn(date(2026, 12, 16), days)
		self.assertEqual(len(days), 13)

	def test_2027_moves_sundays_to_monday(self):
		days = public_holidays.get_south_african_holidays(2027)
		self.assertEqual(days[date(2027, 3, 26)], "Good Friday")
		self.assertEqual(days[date(2027, 3, 29)], "Family Day")
		self.assertEqual(days[date(2027, 3, 22)], "Human Rights Day (observed)")
		self.assertEqual(days[date(2027, 12, 27)], "Day of Goodwill (observed)")
		self.assertEqual(len(days), 14)


class TestSeed(FrappeTestCase):
	def setUp(self):
		self.company = frappe.defaults.get_global_default("company")
		frappe.db.set_value("Company", self.company, "default_holiday_list", None)
		frappe.db.delete("Holiday", {"parent": public_holidays.LIST_NAME})
		frappe.db.delete("Holiday List", public_holidays.LIST_NAME)

	def tearDown(self):
		frappe.db.rollback()

	def test_a_company_without_a_list_gets_one_and_twice_adds_nothing(self):
		name = public_holidays.seed()
		self.assertEqual(frappe.db.get_value("Company", self.company, "default_holiday_list"), name)
		count = frappe.db.count("Holiday", {"parent": name})
		self.assertEqual(count, 27)
		public_holidays.seed()
		self.assertEqual(frappe.db.count("Holiday", {"parent": name}), count)

	def test_a_short_list_is_widened_and_keeps_its_own_days(self):
		frappe.get_doc(
			{
				"doctype": "Holiday List",
				"holiday_list_name": "Short list",
				"from_date": "2026-01-01",
				"to_date": "2026-06-30",
				"holidays": [{"holiday_date": "2026-02-02", "description": "Office day off"}],
			}
		).insert()
		frappe.db.set_value("Company", self.company, "default_holiday_list", "Short list")
		public_holidays.seed()
		doc = frappe.get_doc("Holiday List", "Short list")
		self.assertEqual(getdate(doc.to_date), date(2027, 12, 27))
		self.assertTrue(public_holidays.is_holiday("2026-02-02"))
		self.assertTrue(public_holidays.is_holiday("2027-12-27"))
		frappe.delete_doc("Holiday List", "Short list", force=True)


class TestServiceDays(FrappeTestCase):
	def test_the_next_open_day_skips_a_holiday(self):
		zone = make_zone("Holiday zone", weekday="Wednesday")
		with patch.object(
			public_holidays, "is_holiday", side_effect=lambda day: getdate(day) == date(2026, 12, 16)
		):
			self.assertEqual(route_zones.get_next_open_day(zone, getdate("2026-12-14")), date(2026, 12, 23))

	def test_reschedule_days_leave_out_holidays(self):
		visit = frappe._dict(
			customer="_Test Customer", scheduled_date="2099-01-01", customer_request=None, status="Upcoming"
		)
		with (
			patch.object(visit_changes, "is_before_cut_off", return_value=True),
			patch.object(
				visit_changes, "getdate", side_effect=lambda value=None: getdate(value or "2026-12-14")
			),
			patch.object(public_holidays, "get_holidays", return_value={date(2026, 12, 16)}),
		):
			days = visit_changes.get_reschedule_dates(visit)
		self.assertIn(date(2026, 12, 15), days)
		self.assertNotIn(date(2026, 12, 16), days)
