import frappe
from frappe import _
from frappe.model.document import Document


class EvergroPortalSettings(Document):
	def validate(self):
		position = self.standard_price_position_percent
		# A saved empty value reads as the default; 0 and 100 would make Standard the same price as a neighbour
		if position not in (None, "") and not 1 <= position <= 99:
			frappe.throw(_("Standard price position must be between 1 and 99 percent."))
