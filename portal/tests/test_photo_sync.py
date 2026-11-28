import frappe
from frappe.tests.utils import FrappeTestCase

from portal.tests.e2e_seed import make_png
from portal.tests.utils import make_customer_with_login, make_user

PHOTO = "/files/photo-sync-face.png"
OTHER_PHOTO = "/files/photo-sync-other.png"
LOGO = "/files/photo-sync-logo.png"


def make_contact(first_name: str, user: str | None = None, links: tuple = ()) -> str:
	contact = frappe.get_doc(
		{
			"doctype": "Contact",
			"first_name": first_name,
			"user": user,
			"links": [{"link_doctype": doctype, "link_name": name} for doctype, name in links],
		}
	)
	contact.insert(ignore_permissions=True)
	return contact.name


def make_lead(first_name: str) -> str:
	return frappe.get_doc({"doctype": "Lead", "first_name": first_name}).insert(ignore_permissions=True).name


def make_company_customer(name: str, user: str) -> str:
	customer = frappe.get_doc(
		{
			"doctype": "Customer",
			"customer_name": name,
			"customer_type": "Company",
			"customer_group": frappe.db.get_value("Customer Group", {"is_group": 0}),
			"territory": frappe.db.get_value("Territory", {"is_group": 0}),
			"portal_users": [{"user": user}],
		}
	)
	customer.insert(ignore_permissions=True)
	return customer.name


def set_photo(doctype: str, name: str, file_url: str) -> None:
	doc = frappe.get_doc(doctype, name)
	doc.set("user_image" if doctype == "User" else "image", file_url)
	doc.save(ignore_permissions=True)


def photo(doctype: str, name: str) -> str | None:
	return frappe.db.get_value(doctype, name, "user_image" if doctype == "User" else "image")


class TestPhotoSync(FrappeTestCase):
	def setUp(self):
		# One person: a login, an individual customer, a contact for both and the lead they started as
		suffix = frappe.generate_hash(length=6)
		self.user = f"photo-{suffix}@example.com"
		self.customer = make_customer_with_login(self.user, f"Photo Person {suffix}")
		self.lead = make_lead(f"Photo Lead {suffix}")
		frappe.db.set_value("Customer", self.customer, "lead_name", self.lead)
		self.contact = make_contact("Photo", self.user, (("Customer", self.customer), ("Lead", self.lead)))
		# The same person also works for a business, with a colleague
		self.company = make_company_customer(f"Photo Business {suffix}", self.user)
		self.colleague = make_user(f"colleague-{suffix}@example.com", "Colleague Person")
		frappe.get_doc("Customer", self.company).append("portal_users", {"user": self.colleague}).save(
			ignore_permissions=True
		)
		self.colleague_contact = make_contact("Colleague", self.colleague, (("Customer", self.company),))

	def test_a_user_photo_fills_the_empty_contact_customer_and_lead(self):
		set_photo("User", self.user, PHOTO)
		self.assertEqual(photo("Contact", self.contact), PHOTO)
		self.assertEqual(photo("Customer", self.customer), PHOTO)
		self.assertEqual(photo("Lead", self.lead), PHOTO)

	def test_it_works_from_every_side(self):
		set_photo("Lead", self.lead, PHOTO)
		self.assertEqual(photo("User", self.user), PHOTO)
		self.assertEqual(photo("Customer", self.customer), PHOTO)
		self.assertEqual(photo("Contact", self.contact), PHOTO)

	def test_a_photo_that_is_there_is_kept(self):
		frappe.db.set_value("Contact", self.contact, "image", OTHER_PHOTO)
		set_photo("Customer", self.customer, PHOTO)
		self.assertEqual(photo("Contact", self.contact), OTHER_PHOTO)
		self.assertEqual(photo("User", self.user), PHOTO)

	def test_a_persons_photo_never_reaches_a_business_or_a_colleague(self):
		set_photo("User", self.user, PHOTO)
		self.assertFalse(photo("Customer", self.company))
		self.assertFalse(photo("User", self.colleague))
		self.assertFalse(photo("Contact", self.colleague_contact))

	def test_a_business_logo_fills_its_people_that_have_no_photo(self):
		frappe.db.set_value("User", self.user, "user_image", PHOTO)
		set_photo("Customer", self.company, LOGO)
		self.assertEqual(photo("User", self.colleague), LOGO)
		self.assertEqual(photo("Contact", self.colleague_contact), LOGO)
		self.assertEqual(photo("User", self.user), PHOTO)
		# Only the business's own people: the person's individual customer is not one of them
		self.assertFalse(photo("Customer", self.customer))

	def test_clearing_a_photo_spreads_nothing(self):
		set_photo("User", self.user, PHOTO)
		set_photo("User", self.user, "")
		self.assertEqual(photo("Contact", self.contact), PHOTO)

	def test_a_private_photo_gets_a_file_row_on_each_record_it_reaches(self):
		file = frappe.get_doc(
			{
				"doctype": "File",
				"file_name": "photo-sync-private.png",
				"is_private": 1,
				"attached_to_doctype": "User",
				"attached_to_name": self.user,
				"attached_to_field": "user_image",
				"content": make_png((20, 90, 50), self.user),
			}
		).insert(ignore_permissions=True)
		set_photo("User", self.user, file.file_url)
		for doctype, name in (("Contact", self.contact), ("Customer", self.customer), ("Lead", self.lead)):
			with self.subTest(doctype=doctype):
				self.assertTrue(
					frappe.db.exists(
						"File",
						{"file_url": file.file_url, "attached_to_doctype": doctype, "attached_to_name": name},
					)
				)
