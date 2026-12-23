import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from portal.services import area_rates, pricing


class EvergroPortalSettings(Document):
	def validate(self):
		position = self.standard_price_position_percent
		# A saved empty value reads as the default; 0 and 100 would make Standard the same price as a neighbour
		if position not in (None, "") and not 1 <= position <= 99:
			frappe.throw(_("Standard price position must be between 1 and 99 percent."))
		self.assert_minimums_are_in_use()

	def assert_minimums_are_in_use(self):
		"""Once the minimum has an Item Price, a change here would do nothing, so it is refused (spec 070)."""
		before = self.get_doc_before_save() or {}
		for frequency, field in area_rates.MINIMUM_FIELDS.items():
			item = area_rates.MINIMUM_ITEMS[frequency]
			if flt(self.get(field)) != flt(before.get(field)) and pricing.get_selling_rate(item) is not None:
				frappe.throw(
					_("Change the Item Price of {0} instead: that is the minimum in use.").format(item)
				)
