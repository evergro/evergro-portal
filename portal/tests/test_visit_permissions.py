import frappe
from frappe.tests.utils import FrappeTestCase

from portal.tests import walkthrough_seed
from portal.tests.e2e_seed import make_png
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address, make_visit

MINE = "visit-perm-mine@example.com"
THEIRS = "visit-perm-theirs@example.com"


def attach_photo(visit) -> "frappe.model.document.Document":
	file = frappe.get_doc(
		{
			"doctype": "File",
			"file_name": f"{visit.name}-before.png",
			"is_private": 1,
			"attached_to_doctype": "Service Visit",
			"attached_to_name": visit.name,
			"attached_to_field": "before_photo",
			"content": make_png((10, 120, 40), visit.name),
		}
	).insert(ignore_permissions=True)
	visit.db_set("before_photo", file.file_url)
	return file


class TestVisitPermissions(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		mine = make_customer_with_login(MINE, "Visit Perm Mine")
		theirs = make_customer_with_login(THEIRS, "Visit Perm Theirs")
		cls.my_visit = make_visit(mine, make_address(mine))
		cls.their_visit = make_visit(theirs, make_address(theirs))
		cls.my_photo = attach_photo(cls.my_visit)
		cls.their_photo = attach_photo(cls.their_visit)

	def can(self, ptype, doc, user):
		return frappe.has_permission(doc.doctype, ptype, doc=doc, user=user)

	def test_a_customer_reads_their_own_visit(self):
		self.assertTrue(self.can("read", self.my_visit, MINE))

	def test_a_customer_cannot_read_another_customers_visit(self):
		self.assertFalse(self.can("read", self.their_visit, MINE))

	def test_a_customer_cannot_change_their_visit(self):
		self.assertFalse(self.can("write", self.my_visit, MINE))
		self.assertFalse(self.can("delete", self.my_visit, MINE))

	def test_a_list_holds_only_their_visits(self):
		frappe.set_user(MINE)
		try:
			names = frappe.get_list("Service Visit", pluck="name")
		finally:
			frappe.set_user("Administrator")
		self.assertIn(self.my_visit.name, names)
		self.assertNotIn(self.their_visit.name, names)

	def test_staff_keep_their_role_permissions(self):
		self.assertTrue(self.can("write", self.their_visit, "Administrator"))
		staff = frappe.get_all("Has Role", {"role": "System Manager", "parenttype": "User"}, pluck="parent")
		system_user = next(user for user in staff if user not in ("Administrator", "Guest"))
		self.assertTrue(self.can("read", self.their_visit, system_user))

	def test_the_private_photo_follows_the_visit(self):
		self.assertTrue(self.can("read", self.my_photo, MINE))
		self.assertFalse(self.can("read", self.their_photo, MINE))
		self.assertFalse(self.can("read", self.my_photo, "Guest"))

	def test_office_staff_read_visits_but_do_not_change_them(self):
		# Spec 040: the walk-through staff (Sales Manager) checks the visits a subscription made
		staff = walkthrough_seed.make_staff_user()
		self.assertTrue(self.can("read", self.my_visit, staff))
		self.assertFalse(self.can("write", self.my_visit, staff))
		self.assertFalse(self.can("delete", self.my_visit, staff))
