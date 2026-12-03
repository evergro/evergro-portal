import frappe
from frappe import _
from frappe.model.document import Document


class AreaRateSlice(Document):
	def validate(self):
		if self.to_area and self.to_area <= self.from_area:
			frappe.throw(_("Row {0}: To area must be above From area.").format(self.idx))
