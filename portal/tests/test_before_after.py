"""Before and after photos on the quotation page (spec 055)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.services import before_after, quote_link, quote_portal
from portal.tests.test_quote_follow_up import make_item
from portal.tests.test_quote_link import get_key, make_once_off_quote
from portal.tests.utils import make_customer_with_login

EMAIL = "before-after@example.com"
PUBLIC_BEFORE = "/files/before-test.jpg"
PUBLIC_AFTER = "/files/after-test.jpg"
PRIVATE = "/private/files/secret.jpg"


def set_pair(before=PUBLIC_BEFORE, after=PUBLIC_AFTER, caption="Same garden, one visit later."):
	frappe.db.set_value(
		"Item",
		make_item(),
		{"custom_before_image": before, "custom_after_image": after, "custom_before_after_caption": caption},
	)


class TestBeforeAfter(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.customer = make_customer_with_login(EMAIL, "Before After Customer")
		set_pair(None, None, None)

	def tearDown(self):
		set_pair(None, None, None)

	def test_an_item_with_both_photos_gives_the_pair(self):
		set_pair()
		self.assertEqual(
			before_after.get_before_after(make_item()),
			{"before": PUBLIC_BEFORE, "after": PUBLIC_AFTER, "caption": "Same garden, one visit later."},
		)

	def test_an_item_without_photos_or_one_photo_or_none_gives_nothing(self):
		self.assertIsNone(before_after.get_before_after(make_item()))
		set_pair(after=None)
		self.assertIsNone(before_after.get_before_after(make_item()))
		self.assertIsNone(before_after.get_before_after(None))
		self.assertIsNone(before_after.get_before_after("No such item"))

	def test_a_private_photo_is_never_returned(self):
		set_pair(after=PRIVATE)
		self.assertIsNone(before_after.get_before_after(make_item()))

	def test_the_guest_quote_carries_the_pair(self):
		set_pair()
		quotation = make_once_off_quote(self.customer, optional_rates=[200])
		lines = quote_link.get_shared_quote(quotation.name, get_key(quotation.name))["lines"]
		self.assertEqual(lines[0]["beforeAfter"]["before"], PUBLIC_BEFORE)
		self.assertEqual(lines[0]["beforeAfter"]["caption"], "Same garden, one visit later.")

	def test_the_guest_quote_has_null_without_photos(self):
		quotation = make_once_off_quote(self.customer)
		lines = quote_link.get_shared_quote(quotation.name, get_key(quotation.name))["lines"]
		self.assertIsNone(lines[0]["beforeAfter"])

	def test_the_portal_quote_carries_the_pair(self):
		set_pair()
		quotation = make_once_off_quote(self.customer)
		lines = quote_portal.get_quote(self.customer, quotation.name)["lines"]
		self.assertEqual(lines[0]["beforeAfter"]["after"], PUBLIC_AFTER)
