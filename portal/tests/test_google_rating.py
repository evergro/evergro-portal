"""Evergro's Google rating on the public pages (spec 039), with Google mocked: billing is off."""

from unittest.mock import MagicMock, patch

import frappe
import requests
from frappe.tests.utils import FrappeTestCase

from portal.api import promo
from portal.services import google_rating
from portal.tests.utils import get_type_keys

GET = "portal.services.google_rating.requests.get"


def make_review(rating: int, text: str, when: str) -> dict:
	return {
		"rating": rating,
		"text": {"text": text},
		"publishTime": when,
		"relativePublishTimeDescription": "recently",
		"authorAttribution": {"displayName": f"Author {when}", "photoUri": "https://example.com/a.png"},
	}


PLACE = {
	"rating": 4.76,
	"userRatingCount": 37,
	"googleMapsUri": "https://maps.google.com/?cid=1",
	"reviews": [
		make_review(5, "Great", "2026-11-01T00:00:00Z"),
		make_review(3, "Fine", "2026-11-20T00:00:00Z"),
		make_review(5, "", "2026-11-25T00:00:00Z"),
		make_review(4, "Good", "2026-11-10T00:00:00Z"),
		make_review(5, "Lovely", "2026-11-15T00:00:00Z"),
		make_review(5, "Oldest", "2026-01-01T00:00:00Z"),
	],
}


def answer(json=None, error=None):
	response = MagicMock()
	response.json.return_value = json
	response.raise_for_status.side_effect = error
	return response


class TestGoogleRating(FrappeTestCase):
	def setUp(self):
		google_rating.clear()
		frappe.db.delete("Error Log", {"method": google_rating.ERROR_TITLE})
		self.company = frappe.defaults.get_global_default("company")
		frappe.db.set_value("Company", self.company, "custom_google_place_id", "ChIJ-test-place")
		frappe.conf.google_maps_api_key = frappe.conf.get("google_maps_api_key") or "test-key"

	def tearDown(self):
		google_rating.clear()

	def test_the_job_keeps_the_rating_and_the_newest_three_good_reviews_with_text(self):
		with patch(GET, return_value=answer(PLACE)):
			google_rating.refresh()
		rating = google_rating.get_rating()
		self.assertEqual((rating["rating"], rating["count"]), (4.8, 37))
		self.assertEqual([review["text"] for review in rating["reviews"]], ["Lovely", "Good", "Great"])
		self.assertEqual(list(rating), get_type_keys("GoogleRating"))
		self.assertEqual(list(rating["reviews"][0]), get_type_keys("GoogleReview"))

	def test_an_empty_cache_shows_nothing_and_the_guest_method_never_calls_google(self):
		frappe.set_user("Guest")
		try:
			with patch(GET) as get:
				self.assertIsNone(promo.get_google_rating())
			get.assert_not_called()
		finally:
			frappe.set_user("Administrator")

	def test_a_google_error_writes_one_error_log_a_day_and_keeps_nothing(self):
		before = frappe.db.count("Error Log", {"method": "Google rating not refreshed"})
		with patch(GET, return_value=answer(error=requests.HTTPError("403"))):
			google_rating.refresh()
			google_rating.refresh()
		self.assertEqual(frappe.db.count("Error Log", {"method": "Google rating not refreshed"}), before + 1)
		self.assertIsNone(google_rating.get_rating())

	def test_no_place_id_calls_nothing(self):
		frappe.db.set_value("Company", self.company, "custom_google_place_id", None)
		with patch(GET) as get:
			google_rating.refresh()
		get.assert_not_called()

	def test_a_cleared_cache_shows_the_last_refresh_again_without_calling_google(self):
		with patch(GET, return_value=answer(PLACE)):
			google_rating.refresh()
		frappe.cache.delete_value(google_rating.CACHE_KEY)
		with patch(GET) as get:
			self.assertEqual(google_rating.get_rating()["count"], 37)
		get.assert_not_called()

	def test_a_stored_rating_older_than_three_days_is_not_shown(self):
		frappe.db.set_global(google_rating.STORED_KEY, '{"on": "2020-01-01", "rating": {"rating": 5}}')
		self.assertIsNone(google_rating.get_rating())
