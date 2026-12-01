import itertools

import frappe
from frappe import _
from frappe.model.document import Document


class LawnAreaBand(Document):
	def validate(self):
		if self.to_area <= self.from_area:
			frappe.throw(_("The band must end above where it starts."))
		self.assert_no_overlap()
		self.assert_one_plan_for_each_frequency()
		assert_no_gap([*get_ranges(exclude=self.name), (self.from_area, self.to_area, self.name)])

	def on_trash(self):
		assert_no_gap(get_ranges(exclude=self.name))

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


def get_ranges(exclude: str | None = None) -> list[tuple]:
	rows = frappe.get_all("Lawn Area Band", fields=["from_area", "to_area", "name"], order_by="from_area")
	return [(row.from_area, row.to_area, row.name) for row in rows if row.name != exclude]


def assert_no_gap(ranges: list[tuple]) -> None:
	"""Between the smallest and the largest band every area has a band. Outside them the office quotes by hand."""
	ordered = sorted(ranges)
	for (_start, end, _name), (next_start, _next_end, _next_name) in itertools.pairwise(ordered):
		if next_start > end:
			frappe.throw(
				_("Bands must not leave a gap. Nothing covers {0} to {1} m².").format(
					round(end, 1), round(next_start, 1)
				)
			)
