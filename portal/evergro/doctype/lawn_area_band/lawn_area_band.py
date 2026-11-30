import frappe
from frappe import _
from frappe.model.document import Document


class LawnAreaBand(Document):
	def validate(self):
		if self.to_area <= self.from_area:
			frappe.throw(_("The band must end above where it starts."))
		self.assert_no_overlap()
		self.assert_one_plan_for_each_frequency()

	def assert_no_overlap(self):
		overlapping = frappe.db.exists(
			"Lawn Area Band",
			{"name": ["!=", self.name], "from_area": ["<", self.to_area], "to_area": [">", self.from_area]},
		)
		if overlapping:
			frappe.throw(_("This band overlaps {0}.").format(overlapping))

	def assert_one_plan_for_each_frequency(self):
		frequencies = [row.frequency for row in self.plans]
		if len(frequencies) != len(set(frequencies)):
			frappe.throw(_("Each frequency can have only one plan."))
