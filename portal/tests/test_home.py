import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, getdate, nowdate

from portal.api import portal as portal_api
from portal.api.portal import get_home
from portal.services import notifications
from portal.tests.payment_utils import make_card
from portal.tests.utils import get_type_keys, make_customer_with_login
from portal.tests.visit_utils import make_address, make_visit


def days_from_today(days: int) -> str:
	return add_days(nowdate(), days)


class TestHome(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def test_the_response_has_the_keys_of_the_home_type(self):
		make_customer_with_login("home-keys@example.com", "Home Keys Customer")
		frappe.set_user("home-keys@example.com")
		self.assertEqual(sorted(get_home()), sorted(get_type_keys("HomeData")))

	def test_the_greeting_is_the_persons_first_name_not_the_customers(self):
		make_customer_with_login("home-name@example.com", "Greenfield Estates", "Hana Home")
		frappe.set_user("home-name@example.com")
		self.assertEqual(get_home()["firstName"], "Hana")

	def test_a_new_customer_has_no_visits_yet(self):
		make_customer_with_login("home-empty@example.com", "Home Empty Customer")
		frappe.set_user("home-empty@example.com")
		home = get_home()
		self.assertIsNone(home["nextVisit"])
		self.assertIsNone(home["lastVisit"])

	def test_a_guest_is_refused(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			get_home()

	def test_visits_delivered_counts_this_years_completed_visits_of_this_customer_only(self):
		customer = make_customer_with_login("home-delivered@example.com", "Home Delivered")
		other = make_customer_with_login("home-delivered-other@example.com", "Home Delivered Other")
		address, other_address = (
			make_address(customer, "1 Delivered Lane"),
			make_address(other, "2 Delivered Lane"),
		)
		year = getdate().year
		for day in (f"{year}-01-05", f"{year}-01-12"):
			make_visit(customer, address, scheduled_date=day, status="Completed")
		make_visit(customer, address, scheduled_date=f"{year}-01-19", status="Skipped", reason="Rain")
		make_visit(customer, address, scheduled_date=f"{year - 1}-12-29", status="Completed")
		make_visit(other, other_address, scheduled_date=f"{year}-01-05", status="Completed")
		frappe.set_user("home-delivered@example.com")
		self.assertEqual(get_home()["visitsDelivered"], 2)


class TestHomeVisits(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = make_customer_with_login("home-visits@example.com", "Home Visits Customer")
		cls.other = make_customer_with_login("home-visits-other@example.com", "Home Visits Other")
		address = make_address(cls.customer, "3 Home Lane")

		def visit(days, status, **values):
			return make_visit(
				cls.customer, address, scheduled_date=days_from_today(days), status=status, **values
			)

		cls.next = visit(2, "Upcoming")
		later = visit(9, "Upcoming")
		visit(-1, "Upcoming")
		visit(1, "Rescheduled", reason="Rain", rescheduled_to=later.name)
		cls.last = visit(-5, "Completed", summary="Mowed and edged")
		visit(-12, "Completed")
		visit(-2, "Skipped", reason="Gate locked")

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_the_next_visit_is_the_earliest_upcoming_one_from_today(self):
		frappe.set_user("home-visits@example.com")
		self.assertEqual(get_home()["nextVisit"]["id"], self.next.name)

	def test_the_last_visit_is_the_latest_completed_one(self):
		frappe.set_user("home-visits@example.com")
		last = get_home()["lastVisit"]
		self.assertEqual(last["id"], self.last.name)
		self.assertEqual(last["summary"], "Mowed and edged")

	def test_the_visits_have_the_keys_of_the_visit_type(self):
		frappe.set_user("home-visits@example.com")
		home = get_home()
		self.assertEqual(sorted(home["nextVisit"]), sorted(get_type_keys("Visit")))
		self.assertEqual(sorted(home["lastVisit"]), sorted(get_type_keys("Visit")))

	def test_another_customers_visits_are_never_shown(self):
		frappe.set_user("home-visits-other@example.com")
		home = get_home()
		self.assertIsNone(home["nextVisit"])
		self.assertIsNone(home["lastVisit"])

	def test_a_visit_today_is_the_next_visit(self):
		customer = make_customer_with_login("home-today@example.com", "Home Today Customer")
		today = make_visit(customer, make_address(customer), scheduled_date=nowdate(), status="Upcoming")
		frappe.set_user("home-today@example.com")
		self.assertEqual(get_home()["nextVisit"]["id"], today.name)


class TestHomeNotice(FrappeTestCase):
	"""Each test gets its own customer, so one test's visits never make another's notice."""

	def tearDown(self):
		frappe.set_user("Administrator")

	def make_customer(self, key: str) -> tuple[str, str]:
		email = f"home-notice-{key}@example.com"
		customer = make_customer_with_login(email, f"Home Notice {key}")
		frappe.db.delete("Service Visit", {"customer": customer})
		return customer, make_address(customer, f"{key} Notice Road")

	def reschedule(self, key: str, original_days: int, new_days: int, new_status: str = "Upcoming"):
		customer, address = self.make_customer(key)
		new = make_visit(customer, address, scheduled_date=days_from_today(new_days), status=new_status)
		moved = make_visit(
			customer,
			address,
			scheduled_date=days_from_today(original_days),
			status="Rescheduled",
			reason="Heavy rain",
			rescheduled_to=new.name,
		)
		return moved, new

	def get_notice_as(self, key: str):
		frappe.set_user(f"home-notice-{key}@example.com")
		return get_home()["notice"]

	def test_an_original_date_in_3_days_shows_the_reason_and_the_new_visit(self):
		moved, new = self.reschedule("soon", 3, 10)
		notice = self.get_notice_as("soon")
		self.assertEqual(notice["id"], moved.name)
		self.assertEqual(notice["status"], "Rescheduled")
		self.assertEqual(notice["reason"], "Heavy rain")
		self.assertEqual(notice["newVisitId"], new.name)
		self.assertIsNotNone(notice["newDate"])

	def test_an_original_date_10_days_away_shows_nothing_yet(self):
		self.reschedule("far", 10, 12)
		self.assertIsNone(self.get_notice_as("far"))

	def test_a_new_date_in_3_days_still_shows_after_the_original_date(self):
		moved, _ = self.reschedule("moved", -4, 3)
		self.assertEqual(self.get_notice_as("moved")["id"], moved.name)

	def test_it_stops_once_the_new_visit_is_completed(self):
		self.reschedule("done", -9, -2, new_status="Completed")
		self.assertIsNone(self.get_notice_as("done"))

	def test_it_stops_once_the_new_date_has_passed_even_if_that_visit_was_skipped(self):
		# 4 days ago, so the skipped visit's own notice is over too
		_, new = self.reschedule("new-skipped", -9, -4)
		frappe.db.set_value("Service Visit", new.name, {"status": "Skipped", "reason": "Crew sick"})
		self.assertIsNone(self.get_notice_as("new-skipped"))

	def test_a_new_visit_today_still_shows(self):
		moved, _ = self.reschedule("today", -6, 0)
		self.assertEqual(self.get_notice_as("today")["id"], moved.name)

	def test_a_skipped_visit_shows_until_2_days_after_its_date(self):
		customer, address = self.make_customer("skipped")
		skipped = make_visit(
			customer, address, scheduled_date=days_from_today(-2), status="Skipped", reason="Gate locked"
		)
		notice = self.get_notice_as("skipped")
		self.assertEqual(notice["id"], skipped.name)
		self.assertEqual(notice["reason"], "Gate locked")

	def test_a_skipped_visit_3_days_ago_shows_nothing(self):
		customer, address = self.make_customer("old-skip")
		make_visit(
			customer, address, scheduled_date=days_from_today(-3), status="Skipped", reason="Gate locked"
		)
		self.assertIsNone(self.get_notice_as("old-skip"))

	def test_the_soonest_of_several_is_shown(self):
		customer, address = self.make_customer("several")
		make_visit(customer, address, scheduled_date=days_from_today(1), status="Skipped", reason="Crew sick")
		earlier = make_visit(
			customer, address, scheduled_date=days_from_today(-1), status="Skipped", reason="Gate locked"
		)
		self.assertEqual(self.get_notice_as("several")["id"], earlier.name)

	def test_another_customers_notice_is_never_shown(self):
		self.reschedule("owner", 2, 9)
		self.make_customer("stranger")
		self.assertIsNone(self.get_notice_as("stranger"))


class TestHomeChecklist(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.email = "home-checklist@example.com"
		cls.customer = make_customer_with_login(cls.email, "Home Checklist Customer")
		cls.other_email = "home-checklist-other@example.com"
		cls.other = make_customer_with_login(cls.other_email, "Home Checklist Other")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.delete("DefaultValue", {"defkey": "portal_home_guide_dismissed"})
		frappe.clear_cache()
		frappe.db.delete("Customer Notification Setting")
		frappe.db.set_value(
			"Address", {"address_title": ["like", "Home Checklist%"]}, "custom_access_notes", ""
		)
		frappe.db.delete("Paystack Customer Authorization", {"customer": ["in", [self.customer, self.other]]})

	def get_checklist(self) -> dict:
		frappe.set_user(self.email)
		return get_home()["checklist"]

	def test_a_new_customer_has_only_the_account(self):
		self.assertEqual(
			self.get_checklist(),
			{
				"account": True,
				"profile": False,
				"property": False,
				"contact": False,
				"accessNotes": False,
				"card": False,
				"billingDay": False,
			},
		)

	def test_the_response_has_the_keys_of_the_checklist_type(self):
		self.assertEqual(sorted(self.get_checklist()), sorted(get_type_keys("HomeChecklist")))

	def test_opening_a_channel_does_not_tick_the_contact_method(self):
		notifications.get_settings(self.customer, "email")
		self.assertFalse(self.get_checklist()["contact"])

	def test_saving_a_channel_ticks_the_contact_method(self):
		notifications.get_settings(self.customer, "email")
		notifications.save_settings(self.customer, "email", {"promotions": True})
		self.assertTrue(self.get_checklist()["contact"])

	def test_another_customers_saved_settings_do_not_tick_it(self):
		notifications.save_settings(self.other, "email", {"promotions": True})
		self.assertFalse(self.get_checklist()["contact"])

	def test_access_notes_on_a_property_tick_the_item(self):
		address = make_address(self.customer, "9 Notes Road")
		frappe.db.set_value("Address", address, "custom_access_notes", "Gate code 1234")
		self.assertTrue(self.get_checklist()["accessNotes"])

	def test_access_notes_on_another_customers_property_do_not(self):
		address = make_address(self.other, "10 Notes Road")
		frappe.db.set_value("Address", address, "custom_access_notes", "Gate code 1234")
		self.assertFalse(self.get_checklist()["accessNotes"])

	def test_an_active_card_ticks_the_item_and_an_inactive_one_does_not(self):
		make_card(self.customer, "1111", active=0)
		self.assertFalse(self.get_checklist()["card"])
		make_card(self.customer, "2222", active=1)
		self.assertTrue(self.get_checklist()["card"])

	def test_the_profile_item_follows_the_mobile_number(self):
		frappe.db.set_value("User", self.email, "mobile_no", "")
		self.assertFalse(self.get_checklist()["profile"])
		frappe.db.set_value("User", self.email, "mobile_no", "0825550123")
		self.assertTrue(self.get_checklist()["profile"])

	def test_the_property_item_needs_a_pin_and_a_lawn_area(self):
		address = make_address(self.customer, "12 Notes Road")
		self.assertFalse(self.get_checklist()["property"])
		frappe.db.set_value("Address", address, {"custom_latitude": -26.2, "custom_longitude": 28.0})
		self.assertFalse(self.get_checklist()["property"])
		frappe.db.set_value("Address", address, "custom_lawn_area", 300)
		self.assertTrue(self.get_checklist()["property"])

	def test_another_customers_measured_property_does_not_tick_it(self):
		address = make_address(self.other, "13 Notes Road")
		frappe.db.set_value("Address", address, {"custom_latitude": -26.2, "custom_lawn_area": 300})
		self.assertFalse(self.get_checklist()["property"])

	def test_the_billing_day_item_follows_the_day(self):
		frappe.db.set_value("Customer", self.customer, "custom_billing_day", "")
		self.assertFalse(self.get_checklist()["billingDay"])
		frappe.db.set_value("Customer", self.customer, "custom_billing_day", "5")
		self.assertTrue(self.get_checklist()["billingDay"])

	def test_the_guide_shows_until_it_is_closed_and_the_choice_is_for_that_person_only(self):
		frappe.set_user(self.email)
		self.assertTrue(get_home()["isGuideShown"])
		portal_api.dismiss_home_guide()
		self.assertFalse(get_home()["isGuideShown"])
		frappe.set_user(self.other_email)
		self.assertTrue(get_home()["isGuideShown"])

	def test_the_closed_choice_survives_a_new_session(self):
		frappe.set_user(self.email)
		portal_api.dismiss_home_guide()
		frappe.clear_cache(user=self.email)
		frappe.local.session_obj = None
		self.assertFalse(get_home()["isGuideShown"])
