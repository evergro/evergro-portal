"""A member offer changes the plan by itself: a free add-on or a package upgrade (spec 033 Phases 1 and 2)."""

import frappe
from frappe.utils import flt

from portal.api import portal as portal_api
from portal.services import notifications, offer_subscription, sign_up_lock
from portal.tests.test_offer_sign_up import EMAIL, SignUpCase
from portal.tests.test_offers import make_campaign
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address

ADD_ON = "SRV-POOP-SCOOP-ADDON"
AGENT = "Administrator"


class MemberPlanCase(SignUpCase):
	def setUp(self):
		super().setUp()
		frappe.set_user("Administrator")
		frappe.db.set_single_value("Evergro Portal Settings", "quote_follow_up_agent", AGENT)
		frappe.db.delete("Campaign", {"custom_audience": "Existing clients"})
		frappe.db.delete("DefaultValue", {"defkey": ["like", "portal_member_offer_%"]})
		frappe.set_user("Guest")
		result = self.sign_up(selection=self.selection(answers={}, package="PKG-STANDARD", add_ons=[]))
		self.customer, self.subscription = result["customer"], result["subscription"]
		frappe.set_user("Administrator")
		# These tests are about an existing customer, who has paid (spec 064)
		frappe.db.set_value("Customer", self.customer, sign_up_lock.FLAG, 0)
		self.address = frappe.db.get_value("Subscription", self.subscription, "custom_service_address")
		frappe.db.set_value("Address", self.address, "custom_lawn_verified", 1)
		# The sign-up's own first invoice takes the sign-up discounts, so the offer's are the next invoice's
		self.make_invoice()
		frappe.set_user(EMAIL)
		portal_api.dismiss_home_guide()
		notifications.save_settings(self.customer, "email", {"promotions": True})
		frappe.set_user("Administrator")

	def tearDown(self):
		frappe.set_user("Administrator")

	def make_offer(self, *deals):
		return make_campaign(
			None,
			campaign_name=f"Members {frappe.generate_hash(length=5)}",
			custom_audience="Existing clients",
			custom_reward_type="",
			custom_deals=list(deals),
		).name

	def make_invoice(self):
		frappe.set_user("Administrator")
		doc = frappe.get_doc("Subscription", self.subscription)
		invoice = doc.create_invoice(posting_date=doc.current_invoice_start)
		return {item.item_code: item for item in frappe.get_doc("Sales Invoice", invoice.name).items}

	def accept(self, campaign, property_id=None):
		frappe.set_user(EMAIL)
		self.assertEqual(portal_api.get_member_offer()["id"], campaign)
		return portal_api.respond_to_member_offer(campaign, "accepted", property_id)

	def items(self) -> list[str]:
		doc = frappe.get_doc("Subscription", self.subscription)
		return [frappe.db.get_value("Subscription Plan", row.plan, "item") for row in doc.plans]


class TestFreeAddOn(MemberPlanCase):
	def test_accepting_adds_the_add_on_once_free_on_the_next_invoice_only(self):
		campaign = self.make_offer({"deal_type": "Free add-on", "label": "Free poop scoop", "item": ADD_ON})
		frappe.set_user(EMAIL)
		preview = portal_api.get_member_offer_preview(campaign, self.address)
		self.assertGreater(preview["perMonthAfter"], preview["perMonthBefore"])
		result = self.accept(campaign)
		self.assertEqual(result["perMonthAfter"], preview["perMonthAfter"])
		frappe.set_user("Administrator")
		self.assertEqual(self.items().count(ADD_ON), 1)
		self.assertTrue(
			frappe.db.exists(
				"Comment",
				{"reference_name": self.subscription, "content": ["like", "%Member offer%"]},
			)
		)
		frappe.set_user(EMAIL)
		# Answered: the offer is gone, so a second accept is refused and adds nothing
		with self.assertRaises(frappe.PermissionError):
			portal_api.respond_to_member_offer(campaign, "accepted", self.address)
		frappe.set_user("Administrator")
		self.assertEqual(self.items().count(ADD_ON), 1)
		first = self.make_invoice()
		self.assertEqual((flt(first[ADD_ON].discount_percentage), first[ADD_ON].amount), (100, 0))
		second = self.make_invoice()
		self.assertGreater(second[ADD_ON].amount, 0)

	def test_a_plan_that_has_the_add_on_gets_nothing_added(self):
		campaign = self.make_offer({"deal_type": "Free add-on", "label": "Free poop scoop", "item": ADD_ON})
		self.accept(campaign)
		frappe.set_user("Administrator")
		frappe.db.delete("DefaultValue", {"defkey": ["like", "portal_member_offer_%"]})
		frappe.clear_cache()
		self.accept(campaign)
		frappe.set_user("Administrator")
		self.assertEqual(self.items().count(ADD_ON), 1)

	def test_a_deal_that_does_not_change_the_plan_cannot_be_saved(self):
		for deal in (
			{"deal_type": "Free first cut", "label": "Free cut"},
			{"deal_type": "Percent off first month", "label": "10%", "value": 10},
			{"deal_type": "Free add-on", "label": "Package", "item": "PKG-PREMIUM"},
		):
			with self.assertRaises(frappe.ValidationError):
				self.make_offer(deal)

	def test_another_customers_property_is_refused(self):
		campaign = self.make_offer({"deal_type": "Free add-on", "label": "Free poop scoop", "item": ADD_ON})
		other = make_customer_with_login("member-plan-other@example.com", "Member Plan Other")
		address = make_address(other, "9 Other Road", "Shipping")
		frappe.set_user(EMAIL)
		for method in (
			lambda: portal_api.get_member_offer_preview(campaign, address),
			lambda: portal_api.respond_to_member_offer(campaign, "accepted", address),
		):
			with self.assertRaises(frappe.DoesNotExistError):
				method()
		frappe.set_user("Administrator")
		self.assertNotIn(ADD_ON, self.items())


class TestPackageUpgrade(MemberPlanCase):
	def upgrade_offer(self):
		return self.make_offer(
			{
				"deal_type": "Percent off first month",
				"label": "Premium, half off",
				"value": 50,
				"package": "PKG-PREMIUM",
			}
		)

	def test_standard_to_premium_adds_greencare_and_the_percent_applies_once(self):
		campaign = self.upgrade_offer()
		frappe.set_user(EMAIL)
		preview = portal_api.get_member_offer_preview(campaign, self.address)
		self.accept(campaign)
		frappe.set_user("Administrator")
		items = self.items()
		self.assertIn("PKG-YARD-PREMIUM-WEEKLY", items)
		self.assertNotIn("PKG-YARD-STANDARD-WEEKLY", items)
		added = preview["perMonthAfter"] - preview["perMonthBefore"]
		# Half off what the upgrade adds, once
		line = self.make_invoice()["PKG-YARD-PREMIUM-WEEKLY"]
		self.assertAlmostEqual(line.discount_amount, added / 2, delta=0.01)
		self.assertEqual(flt(self.make_invoice()["PKG-YARD-PREMIUM-WEEKLY"].discount_percentage), 0)

	def test_a_price_agreed_by_hand_is_not_upgraded(self):
		campaign = self.upgrade_offer()
		frappe.db.set_value("Item Price", {"customer": self.customer}, "custom_price_source", "Custom")
		frappe.set_user(EMAIL)
		with self.assertRaisesRegex(frappe.ValidationError, "agreed with us"):
			portal_api.get_member_offer_preview(campaign, self.address)

	def test_an_old_plan_gets_no_upgrade_but_a_todo(self):
		campaign = self.upgrade_offer()
		frappe.set_user("Administrator")
		doc = frappe.get_doc("Subscription", self.subscription)
		# A plan from before packages has no package row, only its services
		doc.plans = []
		doc.append("plans", {"plan": offer_subscription.get_plan("SVC-LAWN-SM", 4, "Month"), "qty": 400})
		doc.save(ignore_permissions=True)
		frappe.set_user(EMAIL)
		self.assertTrue(portal_api.get_member_offer_preview(campaign, self.address)["isByHand"])
		self.accept(campaign)
		frappe.set_user("Administrator")
		self.assertNotIn("PKG-YARD-PREMIUM-WEEKLY", self.items())
		self.assertTrue(
			frappe.db.exists(
				"ToDo", {"reference_name": self.subscription, "description": ["like", "%by hand%"]}
			)
		)


class TestOnceOffDeal(MemberPlanCase):
	"""A once-off add-on in a member offer (spec 049 Decision 14): the day is asked, the money is invoiced now and paid in
	the portal's own checkout; a free one has nothing to pay."""

	def make_clean_up_offer(self, percent: float | None):
		from portal.services.offer_pricing import CLEAN_UP

		deal = (
			{"deal_type": "Free add-on", "label": "Free clean-up", "item": CLEAN_UP}
			if percent is None
			else {
				"deal_type": "Percent off first month",
				"label": "Half-price clean-up",
				"item": CLEAN_UP,
				"value": percent,
			}
		)
		return self.make_offer(deal)

	def test_a_paid_once_off_asks_the_day_and_invoices_it_now(self):
		campaign = self.make_clean_up_offer(50)
		frappe.set_user(EMAIL)
		preview = portal_api.get_member_offer_preview(campaign, self.address)
		self.assertEqual(len(preview["onceOff"]), 1)
		self.assertGreater(preview["amountNow"], 0)
		self.assertTrue(preview["startDates"])
		self.assertEqual(preview["perMonthAfter"], preview["perMonthBefore"])
		with self.assertRaises(frappe.ValidationError):
			portal_api.respond_to_member_offer(campaign, "accepted", self.address)
		day = preview["startDates"][1]
		items_before = self.items()
		result = portal_api.respond_to_member_offer(campaign, "accepted", self.address, day)
		frappe.set_user("Administrator")
		invoice = frappe.get_doc("Sales Invoice", result["invoice"])
		self.assertEqual((invoice.docstatus, invoice.customer), (1, self.customer))
		self.assertEqual(flt(invoice.outstanding_amount), preview["amountNow"])
		self.assertEqual(str(invoice.due_date), frappe.utils.nowdate())
		order = invoice.items[0].sales_order
		self.assertEqual(str(frappe.db.get_value("Sales Order", order, "delivery_date")), day)
		self.assertEqual(self.items(), items_before)

	def test_a_free_once_off_has_nothing_to_pay(self):
		campaign = self.make_clean_up_offer(None)
		frappe.set_user(EMAIL)
		preview = portal_api.get_member_offer_preview(campaign, self.address)
		self.assertEqual(preview["amountNow"], 0)
		result = portal_api.respond_to_member_offer(
			campaign, "accepted", self.address, preview["startDates"][0]
		)
		self.assertIsNone(result["invoice"])

	def test_a_day_outside_the_offered_days_is_refused(self):
		campaign = self.make_clean_up_offer(50)
		frappe.set_user(EMAIL)
		with self.assertRaises(frappe.ValidationError):
			portal_api.respond_to_member_offer(campaign, "accepted", self.address, "2020-01-01")
