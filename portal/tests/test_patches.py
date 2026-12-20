import random

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.patches.copy_contact_profile_to_user import execute
from portal.tests.utils import make_customer_with_login


def add_contact(email: str, mobile_no: str | None = None, **values) -> str:
	# Contact.mobile_no is filled from the phone table, so it is set through a primary mobile row
	phone_nos = [{"phone": mobile_no, "is_primary_mobile_no": 1}] if mobile_no else []
	contact = frappe.get_doc(
		{
			"doctype": "Contact",
			"first_name": "Patch",
			"email_ids": [{"email_id": email, "is_primary": 1}],
			"phone_nos": phone_nos,
			**values,
		}
	)
	contact.insert(ignore_permissions=True)
	return contact.name


def clear_contacts(email: str) -> None:
	# Frappe makes a contact for every new user. Remove it so each test controls its own.
	for name in frappe.get_all("Contact Email", {"email_id": email}, pluck="parent"):
		frappe.delete_doc("Contact", name, force=True, ignore_permissions=True)


class TestCopyContactProfileToUser(FrappeTestCase):
	def user_values(self, email: str) -> dict:
		return frappe.db.get_value("User", email, ["mobile_no", "birth_date", "user_image"], as_dict=True)

	def test_it_fills_blank_user_fields_from_the_contact(self):
		make_customer_with_login("patch-fill@example.com", "Patch Fill")
		clear_contacts("patch-fill@example.com")
		add_contact("patch-fill@example.com", mobile_no="0825550111", image="/files/patch.png")
		frappe.db.set_value("Contact", {"first_name": "Patch"}, "custom_birthday", "1985-02-03")
		execute()
		values = self.user_values("patch-fill@example.com")
		self.assertEqual(values.mobile_no, "0825550111")
		self.assertEqual(str(values.birth_date), "1985-02-03")
		self.assertEqual(values.user_image, "/files/patch.png")

	def test_it_never_overwrites_a_value_the_user_already_has(self):
		make_customer_with_login("patch-keep@example.com", "Patch Keep")
		clear_contacts("patch-keep@example.com")
		add_contact("patch-keep@example.com", mobile_no="0825550222")
		# User.mobile_no is unique and the dev site's demo users hold the 08255509xx numbers
		own = f"07{random.randint(10**7, 10**8 - 1)}"
		frappe.db.set_value("User", "patch-keep@example.com", "mobile_no", own)
		execute()
		self.assertEqual(self.user_values("patch-keep@example.com").mobile_no, own)

	def test_it_leaves_the_contact_as_it_was(self):
		make_customer_with_login("patch-contact@example.com", "Patch Contact")
		clear_contacts("patch-contact@example.com")
		contact = add_contact("patch-contact@example.com", mobile_no="0825550333")
		execute()
		self.assertEqual(frappe.db.get_value("Contact", contact, "mobile_no"), "0825550333")

	def test_it_is_safe_to_run_twice(self):
		make_customer_with_login("patch-twice@example.com", "Patch Twice")
		clear_contacts("patch-twice@example.com")
		add_contact("patch-twice@example.com", mobile_no="0825550444")
		execute()
		first = self.user_values("patch-twice@example.com")
		execute()
		self.assertEqual(self.user_values("patch-twice@example.com"), first)

	def test_a_private_photo_gets_its_own_file_row_for_the_user(self):
		make_customer_with_login("patch-private@example.com", "Patch Private")
		clear_contacts("patch-private@example.com")
		contact = add_contact("patch-private@example.com")
		photo = frappe.get_doc(
			{
				"doctype": "File",
				"file_name": "patch-private.png",
				"content": b"\x89PNG\r\n",
				"is_private": 1,
				"attached_to_doctype": "Contact",
				"attached_to_name": contact,
			}
		).insert(ignore_permissions=True)
		frappe.db.set_value("Contact", contact, "image", photo.file_url)
		execute()
		execute()
		self.assertEqual(self.user_values("patch-private@example.com").user_image, photo.file_url)
		self.assertEqual(
			frappe.db.count(
				"File",
				{
					"file_url": photo.file_url,
					"attached_to_doctype": "User",
					"attached_to_name": "patch-private@example.com",
				},
			),
			1,
		)


class TestMakeCustomDescriptionOptional(FrappeTestCase):
	def test_a_mandatory_description_becomes_optional_and_a_second_run_changes_nothing(self):
		from portal.patches.make_custom_description_optional import execute as make_optional

		made = []
		for doctype in ("Quotation", "Sales Invoice", "Subscription"):
			if not frappe.db.exists("Custom Field", {"dt": doctype, "fieldname": "custom_description"}):
				frappe.get_doc(
					{
						"doctype": "Custom Field",
						"dt": doctype,
						"fieldname": "custom_description",
						"label": "Description",
						"fieldtype": "Small Text",
						"reqd": 1,
					}
				).insert(ignore_permissions=True)
				made.append(doctype)
			else:
				frappe.db.set_value(
					"Custom Field", {"dt": doctype, "fieldname": "custom_description"}, "reqd", 1
				)
		make_optional()
		make_optional()
		for doctype in ("Quotation", "Sales Invoice", "Subscription"):
			self.assertEqual(
				frappe.db.get_value(
					"Custom Field", {"dt": doctype, "fieldname": "custom_description"}, "reqd"
				),
				0,
			)
		for doctype in made:
			frappe.delete_doc(
				"Custom Field", f"{doctype}-custom_description", force=True, ignore_permissions=True
			)
		# Adding a custom field alters the table, which commits it. Without this commit the class rollback keeps the
		# field with its mandatory flag, and every later test that saves a Quotation, invoice or Subscription fails
		frappe.db.commit()
