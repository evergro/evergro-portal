from datetime import date, datetime

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.api.portal import get_profile
from portal.services.serializers import get_date_fields, serialize_customer
from portal.tests.utils import get_type_keys, make_customer_with_login


class TestCustomerSerializer(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def test_it_has_the_keys_of_the_customer_type(self):
		customer = serialize_customer(
			name="Eve Tester",
			first_name="Eve",
			customer_name="Eve Gardens",
			email="eve@example.com",
			phone="",
			birthday="",
			since=datetime(2026, 11, 28),
			image=None,
		)
		self.assertEqual(sorted(customer), sorted(get_type_keys("Customer")))

	def test_the_profile_response_has_the_keys_of_the_customer_type(self):
		make_customer_with_login("serializer-shape@example.com", "Shape Customer")
		frappe.set_user("serializer-shape@example.com")
		self.assertEqual(sorted(get_profile()), sorted(get_type_keys("Customer")))

	def test_since_is_month_and_year(self):
		customer = serialize_customer(
			name="A B",
			first_name="A",
			customer_name="C",
			email="",
			phone="",
			birthday="",
			since=datetime(2022, 3, 9),
			image=None,
		)
		self.assertEqual(customer["since"], "March 2022")


class TestDateFields(FrappeTestCase):
	def test_a_leap_day(self):
		self.assertEqual(
			get_date_fields(date(2024, 2, 29)), {"date": "29 February 2024", "isoDate": "2024-02-29"}
		)

	def test_the_last_day_of_the_year(self):
		self.assertEqual(get_date_fields("2025-12-31"), {"date": "31 December 2025", "isoDate": "2025-12-31"})

	def test_the_first_day_of_the_year_has_a_two_digit_day(self):
		self.assertEqual(get_date_fields(date(2026, 1, 1))["date"], "01 January 2026")

	def test_a_datetime_keeps_only_the_date(self):
		self.assertEqual(get_date_fields(datetime(2025, 6, 18, 23, 59))["isoDate"], "2025-06-18")

	def test_the_display_key_can_be_named(self):
		self.assertEqual(
			get_date_fields(date(2025, 6, 4), display_key="newDate"),
			{"newDate": "04 June 2025", "isoDate": "2025-06-04"},
		)

	def test_no_value_gives_no_keys(self):
		self.assertEqual(get_date_fields(None), {})
