import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, today

from portal.api.portal import (
	get_customers,
	get_home,
	get_private_image,
	get_profile,
	switch_customer,
	update_profile,
)
from portal.services.profile import InvalidBirthday, InvalidPhone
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

	def test_a_login_with_no_name_still_gets_a_profile_and_home(self):
		make_customer_with_login("profile-blank@example.com", "Blank Name Customer", "Blank")
		frappe.db.set_value(
			"User", "profile-blank@example.com", {"first_name": "", "last_name": "", "full_name": ""}
		)
		frappe.set_user("profile-blank@example.com")
		self.assertEqual(get_profile()["firstName"], "there")
		self.assertEqual(get_home()["firstName"], "there")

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
		image = get_profile()["image"]
		self.assertRegex(
			image, r"^/api/method/portal\.api\.portal\.get_private_image\?doctype=User&v=[0-9a-f]{10}$"
		)
		self.assertNotIn("pia", image)

	def test_a_new_private_photo_gets_a_new_url(self):
		make_customer_with_login("profile-version@example.com", "Version Customer", "Val Version")
		frappe.db.set_value("User", "profile-version@example.com", "user_image", "/private/files/one.png")
		frappe.set_user("profile-version@example.com")
		first = get_profile()["image"]
		frappe.db.set_value("User", "profile-version@example.com", "user_image", "/private/files/two.png")
		self.assertNotEqual(get_profile()["image"], first)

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
				{
					"id": "List Business",
					"name": "List Business",
					"isActive": False,
					"isSignUpUnpaid": False,
					"isByTransfer": False,
				},
				{
					"id": "List Personal",
					"name": "List Personal",
					"isActive": True,
					"isSignUpUnpaid": False,
					"isByTransfer": False,
				},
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

	def test_any_form_of_a_mobile_number_is_saved_in_one_form(self):
		make_customer_with_login("update-forms@example.com", "Forms Customer", "Fay Forms")
		frappe.set_user("update-forms@example.com")
		for typed in ("+27 82 555 0188", "27825550188", "082-555-0188", "(082) 555 0188"):
			update_profile(phone=typed)
			self.assertEqual(get_profile()["phone"], "0825550188")

	def test_a_bad_phone_is_refused_and_nothing_is_saved(self):
		make_customer_with_login("update-badphone@example.com", "Bad Phone Customer", "Bo Phone")
		frappe.db.set_value("User", "update-badphone@example.com", "birth_date", "1980-01-01")
		frappe.set_user("update-badphone@example.com")
		for typed in ("", "12345", "0115550188", "08255501889", "phone me"):
			with self.assertRaises(InvalidPhone, msg=typed):
				update_profile(phone=typed, birthday="1990-05-04")
		self.assertEqual(get_profile()["birthday"], "1980-01-01")

	def test_a_number_on_another_login_is_refused(self):
		make_customer_with_login("update-taken1@example.com", "Taken One", "Tia One")
		make_customer_with_login("update-taken2@example.com", "Taken Two", "Tom Two")
		frappe.db.set_value("User", "update-taken1@example.com", "mobile_no", "0825550166")
		frappe.set_user("update-taken2@example.com")
		with self.assertRaises(InvalidPhone):
			update_profile(phone="+27825550166")

	def test_saving_your_own_number_again_works(self):
		make_customer_with_login("update-same@example.com", "Same Customer", "Sam Same")
		frappe.set_user("update-same@example.com")
		update_profile(phone="0825550155")
		update_profile(phone="0825550155", birthday="1985-02-03")
		self.assertEqual(get_profile()["birthday"], "1985-02-03")

	def test_a_birthday_today_or_later_is_refused(self):
		make_customer_with_login("update-future@example.com", "Future Customer", "Fred Future")
		frappe.set_user("update-future@example.com")
		for birthday in (today(), add_days(today(), 1)):
			with self.assertRaises(InvalidBirthday):
				update_profile(phone="0825550144", birthday=birthday)

	def test_a_birthday_that_is_not_a_date_is_refused(self):
		make_customer_with_login("update-baddate@example.com", "Bad Date Customer", "Dee Date")
		frappe.set_user("update-baddate@example.com")
		for birthday in ("1990-02-30", "next week"):
			with self.assertRaises(InvalidBirthday):
				update_profile(phone="0825550133", birthday=birthday)

	def test_an_empty_birthday_clears_it(self):
		make_customer_with_login("update-clear@example.com", "Clear Customer", "Cleo Clear")
		frappe.db.set_value("User", "update-clear@example.com", "birth_date", "1980-01-01")
		frappe.set_user("update-clear@example.com")
		update_profile(phone="0825550122", birthday="")
		self.assertEqual(get_profile()["birthday"], "")

	def test_ids_from_the_client_are_ignored_and_only_your_own_user_changes(self):
		other_customer = make_customer_with_login("update-victim@example.com", "Victim Customer", "Vic Tim")
		make_customer_with_login("update-attacker@example.com", "Attacker Customer", "Al Tacker")
		frappe.db.set_value("User", "update-victim@example.com", "mobile_no", "0825550111")
		frappe.set_user("update-attacker@example.com")
		# Through frappe.call, as a request does, so arguments the method does not declare are dropped
		frappe.call(
			"portal.api.portal.update_profile",
			phone="0825550112",
			customer=other_customer,
			contact="update-victim@example.com",
			user="update-victim@example.com",
		)
		self.assertEqual(frappe.db.get_value("User", "update-victim@example.com", "mobile_no"), "0825550111")
		self.assertEqual(
			frappe.db.get_value("User", "update-attacker@example.com", "mobile_no"), "0825550112"
		)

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
