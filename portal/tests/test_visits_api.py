import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, add_months, get_first_day, getdate, nowdate

from portal.api import portal as portal_api
from portal.tests.utils import get_type_keys, make_customer_with_login
from portal.tests.visit_utils import make_address, make_employee, make_service_item, make_visit

# Visits sit in this year and last year, so the dates read without a year whenever the suite runs.
THIS_YEAR = getdate().year
LAST_YEAR = THIS_YEAR - 1
EMAIL = "visits-api@example.com"
OTHER_EMAIL = "visits-api-other@example.com"


class TestVisitsApi(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = make_customer_with_login(EMAIL, "Visits Api Customer")
		cls.other = make_customer_with_login(OTHER_EMAIL, "Visits Api Other")
		cls.address = make_address(cls.customer, "8 Oxford Road")
		make_service_item("Test Garden Care")
		cls.sipho, cls.thabo = make_employee("Sipho"), make_employee("Thabo")
		visit = cls.make_visit
		cls.done = visit(
			f"{THIS_YEAR}-06-04",
			status="Completed",
			service="Test Garden Care",
			window_start="09:00",
			window_end="11:00",
			arrival_time="9:10",
			finish_time="10:35",
			tasks=[{"task": "Mowed lawn"}, {"task": "Edged borders"}],
			crew=[{"employee": cls.sipho}, {"employee": cls.thabo}],
			team_note="Gate latched",
		)
		cls.later = visit(f"{THIS_YEAR}-07-02", status="Upcoming")
		cls.moved = visit(
			f"{THIS_YEAR}-06-18", status="Rescheduled", reason="Rain", rescheduled_to=cls.later.name
		)
		cls.skipped = visit(f"{LAST_YEAR}-05-07", status="Skipped", reason="Gate locked")
		cls.theirs = make_visit(cls.other, make_address(cls.other), scheduled_date=f"{THIS_YEAR}-06-10")

	@classmethod
	def make_visit(cls, scheduled_date, **values):
		return make_visit(cls.customer, cls.address, scheduled_date=scheduled_date, **values)

	def setUp(self):
		frappe.set_user(EMAIL)

	def tearDown(self):
		frappe.set_user("Administrator")

	def ids(self, visits):
		return [visit["id"] for visit in visits]

	def test_a_month_gives_that_months_visits_in_date_order(self):
		self.assertEqual(
			self.ids(portal_api.get_visits(month=f"{THIS_YEAR}-06")), [self.done.name, self.moved.name]
		)

	def test_an_empty_month_gives_an_empty_list(self):
		self.assertEqual(portal_api.get_visits(month="2024-01"), [])

	def test_only_own_visits(self):
		every_id = self.ids(portal_api.get_visits(page_length=50))
		self.assertNotIn(self.theirs.name, every_id)
		self.assertEqual(len(every_id), 4)

	def test_bad_month_text_gives_a_clear_error(self):
		for month in ("June", "2026-13", "2026-6"):
			with self.subTest(month=month), self.assertRaisesRegex(frappe.ValidationError, "2026-11"):
				portal_api.get_visits(month=month)

	def test_upcoming_come_first_then_the_rest_newest_first(self):
		self.assertEqual(
			self.ids(portal_api.get_visits()),
			[self.later.name, self.moved.name, self.done.name, self.skipped.name],
		)

	def test_paging(self):
		self.assertEqual(
			self.ids(portal_api.get_visits(start=1, page_length=2)), [self.moved.name, self.done.name]
		)

	def test_filter_by_status(self):
		self.assertEqual(self.ids(portal_api.get_visits(status="Skipped")), [self.skipped.name])

	def test_filter_by_service(self):
		self.assertEqual(self.ids(portal_api.get_visits(service="Test Garden Care")), [self.done.name])

	def test_filter_by_year(self):
		self.assertEqual(self.ids(portal_api.get_visits(year=str(LAST_YEAR))), [self.skipped.name])

	def test_filters_together(self):
		self.assertEqual(
			self.ids(portal_api.get_visits(status="Completed", year=str(THIS_YEAR))), [self.done.name]
		)
		self.assertEqual(portal_api.get_visits(status="Completed", year=str(LAST_YEAR)), [])

	def test_an_unknown_status_gives_a_clear_error(self):
		with self.assertRaisesRegex(frappe.ValidationError, "Unknown status"):
			portal_api.get_visits(status="Cancelled")

	def test_the_visit_has_the_keys_of_the_visit_type(self):
		self.assertEqual(sorted(portal_api.get_visit(self.done.name)), sorted(get_type_keys("Visit")))

	def test_a_completed_visit(self):
		visit = portal_api.get_visit(self.done.name)
		weekday = getdate(f"{THIS_YEAR}-06-04").strftime("%A")
		self.assertEqual(visit["date"], f"{weekday} 4 June")
		self.assertEqual(visit["isoDate"], f"{THIS_YEAR}-06-04")
		self.assertEqual(visit["month"], f"June {THIS_YEAR}")
		self.assertEqual(visit["day"], 4)
		self.assertEqual(visit["timeWindow"], "09:00\u201311:00")
		self.assertEqual((visit["arrival"], visit["finish"]), ("09:10", "10:35"))
		self.assertEqual(visit["tasks"], ["Mowed lawn", "Edged borders"])
		self.assertEqual(visit["team"], "Sipho and Thabo")
		self.assertEqual(visit["teamNote"], "Gate latched")
		self.assertEqual(visit["service"], "Test Garden Care")
		self.assertEqual(visit["property"], "8 Oxford Road, Johannesburg")

	def test_a_rescheduled_visit_has_the_reason_and_the_new_visit(self):
		visit = portal_api.get_visit(self.moved.name)
		self.assertEqual(visit["reason"], "Rain")
		weekday = getdate(f"{THIS_YEAR}-07-02").strftime("%A")
		self.assertEqual(visit["newDate"], f"{weekday} 2 July")
		self.assertEqual(visit["newVisitId"], self.later.name)

	def test_the_budget_is_never_returned(self):
		visit = portal_api.get_visit(self.done.name)
		for hidden in ("budgeted_hours", "visit_revenue", "target_rate", "crew", "budgetedHours"):
			self.assertNotIn(hidden, visit)

	def test_another_customers_visit_is_not_found(self):
		with self.assertRaises(frappe.DoesNotExistError):
			portal_api.get_visit(self.theirs.name)
		with self.assertRaises(frappe.DoesNotExistError):
			portal_api.get_visit("SV-does-not-exist")


class TestScheduleOptions(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def test_a_new_customer_without_visits(self):
		make_customer_with_login("options-new@example.com", "Options New")
		frappe.set_user("options-new@example.com")
		options = portal_api.get_schedule_options()
		this_month = get_first_day(nowdate())
		self.assertEqual(options["firstMonth"], this_month.strftime("%Y-%m"))
		self.assertEqual(options["lastMonth"], add_months(this_month, 1).strftime("%Y-%m"))
		self.assertEqual(options["services"], [])
		self.assertIsNone(options["defaultVisitId"])

	def test_the_range_reaches_the_first_and_last_visit(self):
		customer = make_customer_with_login("options-range@example.com", "Options Range")
		address = make_address(customer)
		make_service_item("Test Hedge Trim")
		make_visit(customer, address, scheduled_date="2024-03-05", service="Test Hedge Trim")
		far = add_months(getdate(nowdate()), 6)
		make_visit(customer, address, scheduled_date=far)
		frappe.set_user("options-range@example.com")
		options = portal_api.get_schedule_options()
		self.assertEqual(options["firstMonth"], "2024-03")
		self.assertEqual(options["lastMonth"], far.strftime("%Y-%m"))
		self.assertEqual(options["services"], [{"id": "Test Hedge Trim", "name": "Test Hedge Trim"}])

	def test_the_winter_rest_is_in_the_options_and_its_months_are_in_range(self):
		from portal.tests.plan_utils import set_closure

		make_customer_with_login("options-rest@example.com", "Options Rest")
		start, end = add_months(getdate(nowdate()), 4), add_days(add_months(getdate(nowdate()), 5), 3)
		set_closure(start, end)
		frappe.set_user("options-rest@example.com")
		options = portal_api.get_schedule_options()
		self.assertEqual(options["closures"], [{"from": str(start), "to": str(end)}])
		self.assertEqual(options["lastMonth"], end.strftime("%Y-%m"))
		frappe.set_user("Administrator")
		frappe.db.delete("Service Closure", {"parent": "Evergro Portal Settings"})

	def test_the_review_link_comes_from_the_default_company(self):
		make_customer_with_login("options-review@example.com", "Options Review")
		company = frappe.defaults.get_global_default("company")
		frappe.db.set_value("Company", company, "custom_google_review_url", "https://g.page/r/test/review")
		frappe.set_user("options-review@example.com")
		self.assertEqual(portal_api.get_schedule_options()["reviewUrl"], "https://g.page/r/test/review")
		frappe.set_user("Administrator")
		frappe.db.set_value("Company", company, "custom_google_review_url", None)
		frappe.set_user("options-review@example.com")
		self.assertIsNone(portal_api.get_schedule_options()["reviewUrl"])

	def test_the_default_visit_is_the_next_upcoming_one(self):
		customer = make_customer_with_login("options-default@example.com", "Options Default")
		address = make_address(customer)
		make_visit(customer, address, scheduled_date=add_days(nowdate(), -7), status="Completed")
		soon = make_visit(customer, address, scheduled_date=add_days(nowdate(), 3))
		make_visit(customer, address, scheduled_date=add_days(nowdate(), 10))
		frappe.set_user("options-default@example.com")
		self.assertEqual(portal_api.get_schedule_options()["defaultVisitId"], soon.name)

	def test_without_upcoming_the_default_is_the_latest(self):
		customer = make_customer_with_login("options-latest@example.com", "Options Latest")
		address = make_address(customer)
		make_visit(customer, address, scheduled_date=add_days(nowdate(), -14), status="Completed")
		latest = make_visit(customer, address, scheduled_date=add_days(nowdate(), -7), status="Completed")
		frappe.set_user("options-latest@example.com")
		self.assertEqual(portal_api.get_schedule_options()["defaultVisitId"], latest.name)
