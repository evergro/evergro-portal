import io

import frappe
from frappe.tests.utils import FrappeTestCase
from PIL import Image

from portal.api.portal import get_private_image, get_profile
from portal.services.profile_picture import InvalidPicture, save_profile_picture
from portal.tests.utils import make_customer_with_login

# EXIF tag for GPS information: where a phone photo was taken
GPS_INFO = 0x8825


def make_picture(
	image_format: str = "JPEG", size: tuple[int, int] = (64, 64), with_location: bool = False
) -> io.BytesIO:
	image = Image.new("RGBA" if image_format == "PNG" else "RGB", size, (20, 120, 60))
	output = io.BytesIO()
	options = {}
	if with_location:
		exif = Image.Exif()
		exif[GPS_INFO] = {1: "S", 2: (26.0, 6.0, 0.0)}
		options["exif"] = exif
	image.save(output, format=image_format, **options)
	output.seek(0)
	return output


def get_stored_image(user: str) -> Image.Image:
	frappe.set_user(user)
	get_private_image("User")
	return Image.open(io.BytesIO(frappe.local.response.filecontent))


class TestProfilePicture(FrappeTestCase):
	user = "picture-me@example.com"

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		make_customer_with_login(cls.user, "Picture Customer", "Pip Picture")

	def setUp(self):
		frappe.set_user(self.user)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.set_single_value("Evergro Portal Settings", "max_profile_picture_mb", 5)

	def test_a_jpeg_is_stored_privately_on_the_users_own_record(self):
		image_url = save_profile_picture(make_picture())
		user_image = frappe.db.get_value("User", self.user, "user_image")
		self.assertTrue(user_image.startswith("/private/files/"))
		picture = frappe.get_doc("File", {"file_url": user_image, "attached_to_name": self.user})
		self.assertEqual((picture.is_private, picture.attached_to_doctype), (1, "User"))
		self.assertEqual(get_profile()["image"], image_url)
		self.assertEqual(get_stored_image(self.user).format, "JPEG")

	def test_png_and_webp_keep_their_format(self):
		for image_format in ("PNG", "WEBP"):
			save_profile_picture(make_picture(image_format))
			self.assertEqual(get_stored_image(self.user).format, image_format)

	def test_a_file_that_is_not_an_image_is_refused_and_the_picture_stays(self):
		before = frappe.db.get_value("User", self.user, "user_image")
		for content in (b"%PDF-1.4 not a picture", b"<script>alert(1)</script>", b"\x89PNG\r\n\x1a\nbroken"):
			with self.assertRaises(InvalidPicture):
				save_profile_picture(io.BytesIO(content))
		self.assertEqual(frappe.db.get_value("User", self.user, "user_image"), before)

	def test_a_broken_png_is_refused_even_though_frappe_lets_pillow_load_broken_images(self):
		# Frappe's File module sets ImageFile.LOAD_TRUNCATED_IMAGES for the whole process
		import frappe.core.doctype.file.file
		from PIL import ImageFile

		self.assertTrue(ImageFile.LOAD_TRUNCATED_IMAGES)
		whole = make_picture("PNG", size=(200, 200)).getvalue()
		with self.assertRaises(InvalidPicture):
			save_profile_picture(io.BytesIO(whole[: len(whole) // 2]))

	def test_an_image_type_we_do_not_allow_is_refused(self):
		with self.assertRaises(InvalidPicture):
			save_profile_picture(make_picture("GIF"))

	def test_an_empty_upload_is_refused(self):
		with self.assertRaises(InvalidPicture):
			save_profile_picture(io.BytesIO(b""))

	def test_a_file_over_the_limit_in_settings_is_refused(self):
		frappe.db.set_single_value("Evergro Portal Settings", "max_profile_picture_mb", 1)
		with self.assertRaises(InvalidPicture) as raised:
			save_profile_picture(io.BytesIO(b"\xff" * (1024 * 1024 + 1)))
		self.assertIn("1 MB", str(raised.exception))

	def test_a_big_photo_is_made_smaller_and_loses_its_location(self):
		save_profile_picture(make_picture(size=(2000, 1500), with_location=True))
		stored = get_stored_image(self.user)
		self.assertEqual(stored.size, (512, 384))
		self.assertNotIn(GPS_INFO, stored.getexif())

	def test_a_new_picture_replaces_and_deletes_the_old_one(self):
		save_profile_picture(make_picture(size=(40, 40)))
		old_url = frappe.db.get_value("User", self.user, "user_image")
		save_profile_picture(make_picture(size=(50, 50)))
		self.assertNotEqual(frappe.db.get_value("User", self.user, "user_image"), old_url)
		self.assertFalse(frappe.db.exists("File", {"file_url": old_url, "attached_to_name": self.user}))

	def test_the_same_picture_twice_keeps_it(self):
		save_profile_picture(make_picture(size=(30, 30)))
		save_profile_picture(make_picture(size=(30, 30)))
		self.assertEqual(get_stored_image(self.user).size, (30, 30))

	def test_a_portal_picture_fills_the_linked_records_that_have_none(self):
		contact = frappe.get_doc({"doctype": "Contact", "first_name": "Pip", "user": self.user}).insert(
			ignore_permissions=True
		)
		frappe.db.set_value("Contact", contact.name, "image", None)
		customer = frappe.db.get_value("Portal User", {"user": self.user}, "parent")
		frappe.db.set_value("Customer", customer, "image", None)
		save_profile_picture(make_picture(size=(35, 35)))
		url = frappe.db.get_value("User", self.user, "user_image")
		self.assertEqual(frappe.db.get_value("Contact", contact.name, "image"), url)
		self.assertEqual(frappe.db.get_value("Customer", customer, "image"), url)
