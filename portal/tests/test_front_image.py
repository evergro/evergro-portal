from unittest.mock import MagicMock, patch

import frappe
import requests
from frappe.tests.utils import FrappeTestCase

from portal.services import front_image


def make_jpeg() -> bytes:
	from io import BytesIO

	from PIL import Image

	buffer = BytesIO()
	Image.new("RGB", (4, 4), "green").save(buffer, format="JPEG")
	return buffer.getvalue()


JPEG = make_jpeg()


def get_customer() -> str:
	name = frappe.db.get_value("Customer", {"customer_name": "Front image customer"})
	if name:
		return name
	return (
		frappe.get_doc(
			{
				"doctype": "Customer",
				"customer_name": "Front image customer",
				"customer_type": "Individual",
				"customer_group": frappe.db.get_value("Customer Group", {"is_group": 0}),
				"territory": frappe.db.get_value("Territory", {"is_group": 0}),
			}
		)
		.insert(ignore_permissions=True)
		.name
	)


def make_address(**values):
	values.setdefault("links", [{"link_doctype": "Customer", "link_name": get_customer()}])
	doc = frappe.get_doc(
		{
			"doctype": "Address",
			"address_title": "Front image test",
			"address_type": "Billing",
			"address_line1": "12 Oak Street",
			"city": "Pretoria",
			"country": "South Africa",
			**values,
		}
	)
	return doc.insert(ignore_permissions=True)


def google_response(json=None, content=b"", content_type="application/json"):
	response = MagicMock()
	response.json.return_value = json or {}
	response.content = content
	response.headers = {"Content-Type": content_type}
	return response


def google(metadata_status: str, calls: list | None = None):
	def get(url, params=None, timeout=None):
		if calls is not None:
			calls.append(url)
		if url.endswith("/metadata"):
			return google_response({"status": metadata_status})
		return google_response(content=JPEG, content_type="image/jpeg")

	return get


class FrontImageTestCase(FrappeTestCase):
	def setUp(self):
		self.had_key = "google_maps_api_key" in frappe.conf
		self.old_key = frappe.conf.get("google_maps_api_key")
		frappe.conf.google_maps_api_key = "test-key"

	def tearDown(self):
		if self.had_key:
			frappe.conf.google_maps_api_key = self.old_key
		else:
			frappe.conf.pop("google_maps_api_key", None)


class TestLocation(FrontImageTestCase):
	def test_a_verified_pin_is_the_location(self):
		address = frappe._dict(custom_lawn_verified=1, custom_latitude=-25.7461, custom_longitude=28.1881)
		self.assertEqual(front_image.get_location(address), "-25.746100,28.188100")

	def test_an_unverified_pin_uses_the_address_text(self):
		address = frappe._dict(
			custom_latitude=-25.7,
			custom_longitude=28.1,
			address_line1="12 Oak Street",
			city="Pretoria",
			country="South Africa",
		)
		self.assertEqual(front_image.get_location(address), "12 Oak Street, Pretoria, South Africa")

	def test_no_address_no_location(self):
		self.assertIsNone(front_image.get_location(frappe._dict()))


class TestRefresh(FrontImageTestCase):
	@patch("portal.services.front_image.frappe.enqueue")
	def test_a_new_address_queues_the_job(self, enqueue):
		make_address()
		enqueue.assert_called_once()

	@patch("portal.services.front_image.frappe.enqueue")
	def test_a_lead_property_costs_no_google_call(self, enqueue):
		make_address(links=[])
		enqueue.assert_not_called()

	@patch("portal.services.front_image.frappe.enqueue")
	def test_an_uploaded_photo_is_never_replaced(self, enqueue):
		make_address(image="/private/files/garden.jpg")
		enqueue.assert_not_called()

	def test_street_view_is_stored_when_it_has_imagery(self):
		calls = []
		address = make_address()
		with patch("portal.services.front_image.requests.get", side_effect=google("OK", calls)):
			front_image.refresh_front_image(address.name)
		image = frappe.db.get_value("Address", address.name, "image")
		self.assertTrue(front_image.is_front_image(image))
		self.assertTrue(
			frappe.db.exists("File", {"file_url": image, "attached_to_name": address.name, "is_private": 1})
		)
		self.assertEqual(calls[-1], f"{front_image.GOOGLE}/streetview")

	def test_the_satellite_view_is_stored_without_street_view(self):
		calls = []
		address = make_address()
		with patch("portal.services.front_image.requests.get", side_effect=google("ZERO_RESULTS", calls)):
			front_image.refresh_front_image(address.name)
		self.assertTrue(front_image.is_front_image(frappe.db.get_value("Address", address.name, "image")))
		self.assertEqual(calls[-1], f"{front_image.GOOGLE}/staticmap")

	@patch("portal.services.front_image.frappe.enqueue")
	@patch("portal.services.front_image.requests.get", side_effect=google("OK"))
	def test_the_same_location_does_not_queue_again_and_a_move_does(self, _get, enqueue):
		address = make_address()
		front_image.refresh_front_image(address.name)
		enqueue.reset_mock()
		address = frappe.get_doc("Address", address.name)
		address.save(ignore_permissions=True)
		enqueue.assert_not_called()
		address.address_line1 = "14 Oak Street"
		address.save(ignore_permissions=True)
		enqueue.assert_called_once()

	@patch("portal.services.front_image.requests.get", side_effect=google("REQUEST_DENIED"))
	def test_a_refused_key_leaves_the_leaf_and_logs(self, _get):
		address = make_address()
		errors = frappe.db.count("Error Log")
		front_image.refresh_front_image(address.name)
		self.assertFalse(frappe.db.get_value("Address", address.name, "image"))
		self.assertEqual(frappe.db.count("Error Log"), errors + 1)

	def test_a_failed_lookup_keeps_the_address_and_the_key_out_of_the_error_log(self):
		address = make_address()
		message = "Max retries: location=12+Oak+Street&key=secret-key"
		with (
			patch.dict(frappe.conf, {"google_maps_api_key": "secret-key"}),
			patch("portal.services.front_image.requests.get", side_effect=requests.ConnectionError(message)),
		):
			front_image.refresh_front_image(address.name)
		log = frappe.get_last_doc("Error Log", {"reference_name": address.name})
		self.assertEqual(log.error, "ConnectionError")
		self.assertNotIn("Oak", log.method)
