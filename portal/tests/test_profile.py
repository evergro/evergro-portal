import frappe
from frappe.tests.utils import FrappeTestCase

from portal.api.portal import (
	get_customers,
	get_private_image,
	get_profile,
	switch_customer,
	update_profile,
)
from portal.tests.utils import get_type_keys, make_customer_with_login, make_user_without_customer


class TestProfile(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def test_the_name_is_the_users_and_the_customer_name_is_the_customers(self):
		make_customer_with_login("profile-a@example.com", "Acme Landscapes", "Alice Profile")
		frappe.set_user("profile-a@example.com")
		profile = get_profile()
		self.assertEqual(profile["name"], "Alice Profile")
		self.assertEqual(profile["firstName"], "Alice")
		self.assertEqual(profile["customerName"], "Acme Landscapes")
		self.assertEqual(profile["avatar"], "AP")

	def test_each_login_sees_their_own_person(self):
		make_customer_with_login("profile-b1@example.com", "Shared Name", "Bob One")
		make_customer_with_login("profile-b2@example.com", "Shared Name 2", "Bea Two")
		frappe.set_user("profile-b2@example.com")
		self.assertEqual(get_profile()["name"], "Bea Two")

	def test_phone_birthday_and_photo_come_from_the_user(self):
		make_customer_with_login("profile-user@example.com", "User Fields Customer", "Una Fields")
		frappe.db.set_value(
			"User",
			"profile-user@example.com",
			{"mobile_no": "0825550143", "birth_date": "2001-12-18", "user_image": "/files/una.png"},
		)
		frappe.set_user("profile-user@example.com")
		profile = get_profile()
		self.assertEqual(profile["phone"], "0825550143")
		self.assertEqual(profile["birthday"], "2001-12-18")
		self.assertEqual(profile["image"], "/files/una.png")

	def test_no_phone_or_birthday_gives_empty_text(self):
		make_customer_with_login("profile-empty@example.com", "Empty Fields Customer", "Emma Empty")
		frappe.set_user("profile-empty@example.com")
		profile = get_profile()
		self.assertEqual(profile["phone"], "")
		self.assertEqual(profile["birthday"], "")
		self.assertEqual(profile["email"], "profile-empty@example.com")
		self.assertRegex(profile["since"], r"^[A-Z][a-z]+ \d{4}$")

	def test_no_photo_gives_no_image_so_the_screen_shows_initials(self):
		make_customer_with_login("profile-nophoto@example.com", "No Photo Customer", "Nora Photo")
		frappe.set_user("profile-nophoto@example.com")
		profile = get_profile()
		self.assertIsNone(profile["image"])
		self.assertEqual(profile["avatar"], "NP")

	def test_a_private_photo_is_served_by_the_image_method_without_a_name_in_the_url(self):
		make_customer_with_login("profile-private@example.com", "Private Customer", "Pia Private")
		frappe.db.set_value("User", "profile-private@example.com", "user_image", "/private/files/pia.png")
		frappe.set_user("profile-private@example.com")
		self.assertEqual(
			get_profile()["image"], "/api/method/portal.api.portal.get_private_image?doctype=User"
		)

	def test_the_response_has_the_keys_of_the_customer_type(self):
		make_customer_with_login("profile-keys1@example.com", "Keys One")
		frappe.set_user("profile-keys1@example.com")
		self.assertEqual(sorted(get_profile()), sorted(get_type_keys("Customer")))

	def test_switching_changes_the_customer_but_not_the_person(self):
		make_customer_with_login("profile-two@example.com", "Personal Account", "Pat Person")
		make_customer_with_login("profile-two@example.com", "Business Account")
		frappe.set_user("profile-two@example.com")
		self.assertEqual(get_profile()["customerName"], "Business Account")
		switch_customer("Personal Account")
		profile = get_profile()
		self.assertEqual(profile["customerName"], "Personal Account")
		self.assertEqual(profile["name"], "Pat Person")
		self.assertEqual(profile["avatar"], "PP")

	def test_the_customer_list_marks_the_active_one(self):
		make_customer_with_login("profile-list@example.com", "List Personal")
		make_customer_with_login("profile-list@example.com", "List Business")
		frappe.set_user("profile-list@example.com")
		switch_customer("List Personal")
		self.assertEqual(
			get_customers(),
			[
				{"id": "List Business", "name": "List Business", "isActive": False},
				{"id": "List Personal", "name": "List Personal", "isActive": True},
			],
		)

	def test_a_customer_list_item_has_the_keys_of_the_type(self):
		make_customer_with_login("profile-keys2@example.com", "Keys Customer")
		frappe.set_user("profile-keys2@example.com")
		self.assertEqual(sorted(get_customers()[0]), sorted(get_type_keys("CustomerAccount")))

	def test_a_user_without_a_customer_is_refused(self):
		make_user_without_customer("profile-none@example.com")
		frappe.set_user("profile-none@example.com")
		with self.assertRaises(frappe.PermissionError):
			get_profile()

	def test_a_guest_is_refused(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			get_profile()


class TestUpdateProfile(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def test_it_saves_phone_and_birthday_on_the_user(self):
		make_customer_with_login("update-me@example.com", "Update Customer", "Ula Update")
		frappe.set_user("update-me@example.com")
		update_profile(phone="0825550199", birthday="1990-05-04")
		profile = get_profile()
		self.assertEqual(profile["phone"], "0825550199")
		self.assertEqual(profile["birthday"], "1990-05-04")
		self.assertEqual(profile["name"], "Ula Update")

	def test_it_cannot_change_the_name(self):
		make_customer_with_login("update-name@example.com", "Name Customer", "Ned Name")
		frappe.set_user("update-name@example.com")
		with self.assertRaises(TypeError):
			update_profile(first_name="Someone", last_name="Else")

	def test_a_guest_is_refused(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			update_profile(phone="0825550199")


class TestPrivatePhoto(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def test_the_owner_gets_their_private_photo(self):
		make_customer_with_login("photo-owner@example.com", "Photo Customer", "Olga Photo")
		photo = frappe.get_doc(
			{
				"doctype": "File",
				"file_name": "olga.png",
				"content": b"\x89PNG-olga",
				"is_private": 1,
				"attached_to_doctype": "User",
				"attached_to_name": "photo-owner@example.com",
			}
		).insert(ignore_permissions=True)
		frappe.db.set_value("User", "photo-owner@example.com", "user_image", photo.file_url)
		frappe.set_user("photo-owner@example.com")
		get_private_image("User")
		self.assertEqual(frappe.local.response.filecontent, b"\x89PNG-olga")
		self.assertEqual(frappe.local.response.content_type, "image/png")

	def test_a_photo_attached_to_someone_else_is_not_served(self):
		make_customer_with_login("photo-me@example.com", "Photo Me", "Me Photo")
		make_customer_with_login("photo-other@example.com", "Photo Other", "Other Photo")
		photo = frappe.get_doc(
			{
				"doctype": "File",
				"file_name": "other.png",
				"content": b"\x89PNG-other",
				"is_private": 1,
				"attached_to_doctype": "User",
				"attached_to_name": "photo-other@example.com",
			}
		).insert(ignore_permissions=True)
		frappe.db.set_value("User", "photo-me@example.com", "user_image", photo.file_url)
		frappe.set_user("photo-me@example.com")
		with self.assertRaises(frappe.DoesNotExistError):
			get_private_image("User")
