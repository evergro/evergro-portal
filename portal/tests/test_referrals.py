"""Referrals (spec 010): the code, each friend's status, the discount and the subscription it lands on."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.api import portal as portal_api
from portal.services import referrals
from portal.tests.payment_utils import make_invoice, pay_invoice
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_plan, make_service_item, make_subscription

SETTINGS = referrals.SETTINGS
STANDARD_GROUP = "Standard Visit Test Group"


def make_item_group(name: str) -> str:
	if not frappe.db.exists("Item Group", name):
		frappe.get_doc(
			{"doctype": "Item Group", "item_group_name": name, "parent_item_group": "All Item Groups"}
		).insert(ignore_permissions=True)
	return name


def make_standard_plan(name: str, cost: float, group: str) -> str:
	item = make_service_item(f"{name} item")
	frappe.db.set_value("Item", item, "item_group", group)
	return make_plan(name, item, cost)


def link_friend(referrer: str, friend: str, name: str = "Friend") -> str:
	return (
		frappe.get_doc(
			{
				"doctype": "Customer Referral",
				"referrer": referrer,
				"referred_name": name,
				"referred_customer": friend,
			}
		)
		.insert(ignore_permissions=True)
		.name
	)


class ReferralTestCase(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.group = make_item_group(STANDARD_GROUP)
		cls.other_group = make_item_group("Add-on Test Group")
		cls.standard_plan = make_standard_plan("Referral Standard Plan", 800, cls.group)
		cls.addon_plan = make_standard_plan("Referral Addon Plan", 200, cls.other_group)

	def setUp(self):
		frappe.db.set_single_value(SETTINGS, "referral_item_group", self.group)
		frappe.db.set_single_value(SETTINGS, "referral_percent_per_friend", 10)
		frappe.db.set_single_value(SETTINGS, "referral_percent_cap", 100)
		self.referrer = make_customer_with_login("ref-owner@example.com", "Lindiwe Owner")

	def tearDown(self):
		frappe.set_user("Administrator")


class TestCustomerReferral(ReferralTestCase):
	def test_a_customer_cannot_refer_themselves(self):
		with self.assertRaises(frappe.ValidationError):
			link_friend(self.referrer, self.referrer)

	def test_a_friend_can_be_referred_once(self):
		friend = make_customer_with_login("ref-friend-once@example.com", "Once Friend")
		link_friend(self.referrer, friend)
		other = make_customer_with_login("ref-other@example.com", "Other Owner")
		with self.assertRaises(frappe.UniqueValidationError):
			link_friend(other, friend)

	def test_status_follows_the_linked_customer(self):
		pending = frappe.get_doc(
			{"doctype": "Customer Referral", "referrer": self.referrer, "referred_name": "Not yet"}
		).insert(ignore_permissions=True)
		self.assertEqual(pending.status, "Pending")
		friend = make_customer_with_login("ref-friend-status@example.com", "Status Friend")
		pending.referred_customer = friend
		pending.save(ignore_permissions=True)
		self.assertEqual(pending.status, "Signed up")


class TestReferralCode(ReferralTestCase):
	def test_the_code_is_the_first_name_and_three_digits(self):
		code = referrals.get_or_create_code(self.referrer)
		self.assertRegex(code, r"^LINDIWE\d{3}$")

	def test_the_same_code_comes_back(self):
		self.assertEqual(
			referrals.get_or_create_code(self.referrer), referrals.get_or_create_code(self.referrer)
		)

	def test_customers_named_alike_get_different_codes(self):
		other = make_customer_with_login("ref-owner-two@example.com", "Lindiwe Second")
		codes = {referrals.get_or_create_code(self.referrer), referrals.get_or_create_code(other)}
		self.assertEqual(len(codes), 2)

	def test_the_api_returns_only_the_session_customers_code(self):
		other = make_customer_with_login("ref-owner-three@example.com", "Thandi Third")
		theirs = referrals.get_or_create_code(other)
		frappe.set_user("ref-owner@example.com")
		summary = portal_api.get_referral()
		self.assertNotEqual(summary["code"], theirs)
		self.assertTrue(summary["url"].endswith(f"/{summary['code']}"))

	def test_two_reads_return_the_same_code(self):
		frappe.set_user("ref-owner@example.com")
		self.assertEqual(portal_api.get_referral()["code"], portal_api.get_referral()["code"])

	def test_the_read_is_a_post_so_the_new_code_is_committed(self):
		# Frappe rolls back a GET, which made a new code on every refresh
		self.assertEqual(frappe.allowed_http_methods_for_whitelisted_func[portal_api.get_referral], ["POST"])


class TestFriendStatusAndPercent(ReferralTestCase):
	def make_friend(self, email: str, with_subscription: bool = True) -> str:
		friend = make_customer_with_login(email, "Friend " + email.split("@")[0])
		link_friend(self.referrer, friend, email)
		if with_subscription:
			make_subscription(friend, self.standard_plan)
		return friend

	def make_paying_friend(self, email: str) -> str:
		friend = self.make_friend(email)
		pay_invoice(make_invoice(friend, days_ago=40, due_in=7))
		return friend

	def status_of(self, friend: str) -> str:
		row = frappe.db.get_value("Customer Referral", {"referred_customer": friend}, "*", as_dict=True)
		return referrals.get_friend_status(row)

	def test_no_subscription_yet_is_pending(self):
		friend = self.make_friend("ref-f1@example.com", with_subscription=False)
		self.assertEqual(self.status_of(friend), "Pending")

	def test_a_live_subscription_with_no_paid_invoice_is_pending(self):
		friend = self.make_friend("ref-f2@example.com")
		self.assertEqual(self.status_of(friend), "Pending")

	def test_an_unpaid_overdue_first_invoice_is_still_pending(self):
		friend = self.make_friend("ref-f2b@example.com")
		make_invoice(friend, days_ago=20, due_in=7)
		self.assertEqual(self.status_of(friend), "Pending")

	def test_a_paid_invoice_makes_the_friend_active(self):
		friend = self.make_paying_friend("ref-f2c@example.com")
		self.assertEqual(self.status_of(friend), "Active")

	def test_an_overdue_invoice_pauses_and_paying_resumes(self):
		friend = self.make_paying_friend("ref-f3@example.com")
		invoice = make_invoice(friend, days_ago=20, due_in=7)
		self.assertEqual(self.status_of(friend), "Paused")
		pay_invoice(invoice)
		self.assertEqual(self.status_of(friend), "Active")

	def test_a_cancelled_subscription_is_ended(self):
		friend = self.make_paying_friend("ref-f4@example.com")
		frappe.db.set_value("Subscription", {"party": friend}, "status", "Cancelled")
		self.assertEqual(self.status_of(friend), "Ended")

	def test_each_active_friend_adds_the_percent(self):
		for number in range(3):
			self.make_paying_friend(f"ref-p{number}@example.com")
		self.assertEqual(referrals.get_discount_percent(self.referrer), 30)

	def test_a_referral_campaign_replaces_the_settings_percent_for_its_friends_only(self):
		campaign = frappe.get_doc(
			{
				"doctype": "Campaign",
				"campaign_name": f"Referral test {frappe.generate_hash(length=5)}",
				"naming_series": "SAL-CAM-.YYYY.-",
				"custom_reward_type": "Referral discount",
				"custom_referral_percent": 15,
				"custom_referral_cap": 20,
			}
		).insert(ignore_permissions=True)
		self.make_paying_friend("ref-camp1@example.com")
		through = self.make_paying_friend("ref-camp2@example.com")
		frappe.db.set_value("Customer Referral", {"referred_customer": through}, "campaign", campaign.name)
		self.assertEqual(referrals.get_discount_percent(self.referrer), 20)
		percents = sorted(friend["percent"] for friend in referrals.get_referral(self.referrer)["referrals"])
		self.assertEqual(percents, [10, 15])
		campaign.custom_referral_percent = 0
		campaign.save(ignore_permissions=True)
		self.assertEqual(referrals.get_discount_percent(self.referrer), 20)

	def test_the_discount_stops_at_the_cap(self):
		for number in range(12):
			self.make_paying_friend(f"ref-c{number}@example.com")
		self.assertEqual(referrals.get_discount_percent(self.referrer), 100)

	def test_the_summary_lists_only_own_friends(self):
		self.make_paying_friend("ref-s1@example.com")
		other = make_customer_with_login("ref-s-other@example.com", "Other Referrer")
		link_friend(other, make_customer_with_login("ref-s2@example.com", "Elsewhere Friend"))
		summary = referrals.get_referral(self.referrer)
		self.assertEqual([friend["status"] for friend in summary["referrals"]], ["Active"])
		self.assertEqual(summary["currentPercent"], 10)
		self.assertEqual(summary["referrals"][0]["percent"], 10)


class TestSyncDiscount(ReferralTestCase):
	def setUp(self):
		super().setUp()
		self.subscription = make_subscription(self.referrer, self.standard_plan)
		frappe.db.set_value("Subscription Plan Detail", {"parent": self.subscription}, "qty", 1)

	def amount(self) -> float:
		return frappe.db.get_value("Subscription", self.subscription, "additional_discount_amount")

	def add_friend(self, email: str) -> str:
		friend = make_customer_with_login(email, "Sync " + email.split("@")[0])
		link_friend(self.referrer, friend)
		make_subscription(friend, self.standard_plan)
		pay_invoice(make_invoice(friend, days_ago=40, due_in=7))
		return friend

	def test_ten_percent_of_the_standard_visit(self):
		self.add_friend("ref-y1@example.com")
		referrals.sync_discount(self.referrer)
		self.assertEqual(self.amount(), 80)

	def test_add_on_lines_are_not_discounted(self):
		subscription = frappe.get_doc("Subscription", self.subscription)
		subscription.append("plans", {"plan": self.addon_plan, "qty": 1})
		subscription.save(ignore_permissions=True)
		self.add_friend("ref-y2@example.com")
		referrals.sync_discount(self.referrer)
		self.assertEqual(self.amount(), 80)

	def test_the_discount_returns_to_zero_when_the_friend_leaves(self):
		friend = self.add_friend("ref-y3@example.com")
		referrals.sync_discount(self.referrer)
		frappe.db.set_value("Subscription", {"party": friend}, "status", "Cancelled")
		referrals.sync_discounts()
		self.assertEqual(self.amount(), 0)

	def test_a_second_run_changes_nothing(self):
		self.add_friend("ref-y4@example.com")
		referrals.sync_discount(self.referrer)
		modified = frappe.db.get_value("Subscription", self.subscription, "modified")
		referrals.sync_discount(self.referrer)
		self.assertEqual(frappe.db.get_value("Subscription", self.subscription, "modified"), modified)

	def test_without_the_item_group_nothing_changes_and_the_error_is_logged(self):
		self.add_friend("ref-y5@example.com")
		frappe.db.set_single_value(SETTINGS, "referral_item_group", None)
		before = frappe.db.count("Error Log", {"method": "Referral discount not applied"})
		referrals.sync_discount(self.referrer)
		self.assertEqual(self.amount(), 0)
		self.assertEqual(
			frappe.db.count("Error Log", {"method": "Referral discount not applied"}), before + 1
		)

	def test_a_commercial_referrer_is_skipped(self):
		self.add_friend("ref-y6@example.com")
		from unittest.mock import patch

		with patch.object(referrals, "is_commercial_customer", return_value=True):
			referrals.sync_discount(self.referrer)
		self.assertEqual(self.amount(), 0)

	def test_the_discount_reaches_the_invoice(self):
		self.add_friend("ref-y7@example.com")
		referrals.sync_discount(self.referrer)
		captured = []
		with patch(
			"erpnext.accounts.doctype.sales_invoice.sales_invoice.SalesInvoice.save", autospec=True
		) as save:
			save.side_effect = captured.append
			frappe.get_doc("Subscription", self.subscription).create_invoice(None, None)
		self.assertEqual(captured[0].discount_amount, 80)


def make_price_list_plan(name: str, group: str, rate: float) -> str:
	"""A plan priced from Standard Selling (spec 028), so its `cost` is 0, like the offer's sliced plans."""
	item = make_service_item(f"{name} item")
	frappe.db.set_value("Item", item, "item_group", group)
	if not frappe.db.exists("Item Price", {"item_code": item, "price_list": "Standard Selling"}):
		frappe.get_doc(
			{
				"doctype": "Item Price",
				"item_code": item,
				"price_list": "Standard Selling",
				"price_list_rate": rate,
			}
		).insert(ignore_permissions=True)
	if not frappe.db.exists("Subscription Plan", name):
		frappe.get_doc(
			{
				"doctype": "Subscription Plan",
				"plan_name": name,
				"item": item,
				"price_determination": "Based On Price List",
				"price_list": "Standard Selling",
				"currency": "ZAR",
				"billing_interval": "Month",
				"billing_interval_count": 1,
				"custom_visits_per_month": 4,
			}
		).insert(ignore_permissions=True)
	return name


class TestDiscountOnPriceListPlans(ReferralTestCase):
	"""Spec 032 Phase 1: a sliced plan has cost 0, so the discount must read the rate the invoice bills."""

	def test_ten_percent_of_the_lawn_and_paving_lines_only(self):
		lawn = make_price_list_plan("Referral Sliced Lawn", self.group, 0.8)
		paving = make_price_list_plan("Referral Sliced Paving", self.group, 0.1)
		beds = make_price_list_plan("Referral Sliced Beds", self.other_group, 0.55)
		subscription = frappe.get_doc("Subscription", make_subscription(self.referrer, lawn, qty=1200))
		subscription.append("plans", {"plan": paving, "qty": 400})
		subscription.append("plans", {"plan": beds, "qty": 800})
		subscription.save(ignore_permissions=True)
		friend = make_customer_with_login("ref-sliced@example.com", "Sliced Friend")
		link_friend(self.referrer, friend)
		make_subscription(friend, self.standard_plan)
		pay_invoice(make_invoice(friend, days_ago=40, due_in=7))
		referrals.sync_discount(self.referrer)
		# 10% of (1,200 x R0.80 + 400 x R0.10) = R100; the beds' R440 is not counted
		self.assertEqual(
			frappe.db.get_value("Subscription", subscription.name, "additional_discount_amount"), 100
		)


class TestMoveStandardVisitItemsPatch(FrappeTestCase):
	def test_twice_moves_each_item_once_and_leaves_an_item_staff_moved(self):
		from portal.patches.move_standard_visit_items import execute
		from portal.services import offer_catalogue

		offer_catalogue.seed()
		before = {code: frappe.db.get_value("Item", code, "item_group") for code in offer_catalogue.ESSENTIAL}
		before_group = frappe.db.get_single_value(SETTINGS, "referral_item_group")
		try:
			for code in offer_catalogue.ESSENTIAL:
				frappe.db.set_value("Item", code, "item_group", "Services")
			frappe.db.set_value("Item", "MAT-WASTE", "item_group", "Consumable")
			frappe.db.set_single_value(SETTINGS, "referral_item_group", None)
			execute()
			execute()
			groups = {
				code: frappe.db.get_value("Item", code, "item_group") for code in offer_catalogue.ESSENTIAL
			}
			self.assertEqual(groups.pop("MAT-WASTE"), "Consumable")
			self.assertEqual(set(groups.values()), {"Maintenance Services"})
			self.assertEqual(frappe.db.get_value("Item", "SVC-BEDS", "item_group"), "Services")
			self.assertEqual(
				frappe.db.get_single_value(SETTINGS, "referral_item_group"), "Maintenance Services"
			)
			frappe.db.set_single_value(SETTINGS, "referral_item_group", "Consumable")
			execute()
			self.assertEqual(frappe.db.get_single_value(SETTINGS, "referral_item_group"), "Consumable")
		finally:
			for code, group in before.items():
				frappe.db.set_value("Item", code, "item_group", group)
			frappe.db.set_single_value(SETTINGS, "referral_item_group", before_group)


class TestReferralShape(ReferralTestCase):
	def test_the_summary_has_the_keys_of_the_type(self):
		from portal.tests.utils import get_type_keys

		friend = make_customer_with_login("ref-shape@example.com", "Shape Friend")
		link_friend(self.referrer, friend)
		summary = referrals.get_referral(self.referrer)
		self.assertEqual(sorted(summary), sorted(get_type_keys("ReferralSummary")))
		self.assertEqual(sorted(summary["referrals"][0]), sorted(get_type_keys("Referral")))


class TestSettingsDefaultsPatch(ReferralTestCase):
	def test_unsaved_fields_take_the_defaults_and_saved_ones_stay(self):
		from portal.patches.fill_portal_settings_defaults import execute

		frappe.db.sql("delete from tabSingles where doctype = %s and field != 'modified'", (SETTINGS,))
		frappe.db.set_single_value(SETTINGS, "referral_percent_cap", 50)
		execute()
		execute()
		self.assertEqual(frappe.db.get_single_value(SETTINGS, "referral_percent_per_friend"), 10)
		self.assertEqual(frappe.db.get_single_value(SETTINGS, "referral_percent_cap"), 50)
		self.assertEqual(frappe.db.get_single_value(SETTINGS, "max_access_notes_length"), 500)
