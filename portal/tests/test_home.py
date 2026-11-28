import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from portal.api.portal import get_home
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
