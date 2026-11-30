import frappe
from frappe import _
from frappe.model.document import Document


class CustomerReferral(Document):
	def validate(self):
		if self.referred_customer == self.referrer:
			frappe.throw(_("A customer cannot refer themselves."))
		self.status = "Signed up" if self.referred_customer else "Pending"

	def on_update(self):
		from portal.services import referrals

		referrals.sync_discount(self.referrer)
