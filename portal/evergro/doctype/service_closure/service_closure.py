import frappe
from frappe import _
from frappe.model.document import Document


class ServiceClosure(Document):
	def validate(self):
		if self.to_date < self.from_date:
			frappe.throw(_("Row {0}: To must not be before From.").format(self.idx))
