import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, cint, flt, getdate

from portal.services import price_increase, price_notice

COMPARED = ("subscription", "item", "old_price", "new_price", "old_month", "new_month")


class PriceIncrease(Document):
	"""A change of prices from a day (spec 070 Phase 6). Saving a draft works the preview out; submitting writes the
	prices; cancelling before the day takes them back."""

	def validate(self):
		if not -90 <= flt(self.percent) <= 100 or not flt(self.percent):
			frappe.throw(_("The percent must be between -90 and 100, and not 0."))
		self.assert_notice_days()
		self.set_preview()

	def assert_notice_days(self):
		days = cint(frappe.db.get_single_value("Evergro Portal Settings", "price_increase_notice_days"))
		first = add_days(getdate(), max(days, 1))
		if getdate(self.effective_date) < first:
			frappe.throw(
				_("Customers get {0} days of notice, so the first possible day is {1}.").format(
					days, frappe.utils.formatdate(first)
				)
			)

	def set_preview(self):
		unticked = {row.subscription for row in self.customers if not row.is_included}
		seen = self.get_compared()
		preview = price_increase.get_preview(self)
		for row in preview["customers"]:
			row["is_included"] = int(row["subscription"] not in unticked)
		for table, rows in preview.items():
			self.set(table, [])
			for row in rows:
				self.append(table, row)
		self.set_totals()
		# What is submitted is what staff read. A drawing or price that moved since then stops it
		if self.docstatus == 1 and seen != self.get_compared():
			frappe.throw(_("Prices or plans changed since the preview. Save again and check it once more."))

	def get_compared(self) -> list[tuple]:
		return [tuple(flt_or_text(row.get(field)) for field in COMPARED) for row in self.customers]

	def set_totals(self):
		for row in self.customers:
			if not row.is_included:
				# The package stays; add-ons are everybody's price and still rise
				row.new_month = flt(row.new_month - row.new_price + row.old_price, 2)
				row.new_price = row.old_price
				row.percent = flt((row.new_month - row.old_month) / row.old_month * 100, 2)
				row.note = _("Unticked")
		changing = [row for row in self.customers if row.new_month != row.old_month]
		self.customer_count = len(changing)
		everyone = [*self.customers, *self.not_changed]
		self.old_total = flt(sum(row.old_month for row in everyone), 2)
		self.new_total = flt(sum(row.new_month for row in everyone), 2)
		percents = [row.percent for row in changing]
		self.smallest_percent = min(percents, default=0)
		self.largest_percent = max(percents, default=0)

	def before_submit(self):
		price_increase.assert_no_later_rates(self)

	def on_submit(self):
		price_increase.write(self)

	def before_cancel(self):
		if getdate() >= getdate(self.effective_date):
			frappe.throw(
				_(
					"The new prices have started, so this cannot be undone. Make a new one with a negative percent."
				)
			)

	def on_cancel(self):
		kept = price_increase.take_back(self)
		if kept:
			frappe.msgprint(
				_("These prices stay, because an invoice used them or somebody changed them: {0}").format(
					", ".join(kept)
				)
			)

	@frappe.whitelist()
	def get_notice(self) -> dict:
		"""The words the first customer would read, who can be told, and which channels are on. Nothing is sent."""
		self.check_permission("read")
		return price_notice.get_preview(self)

	@frappe.whitelist()
	def send_notice(self) -> dict:
		self.check_permission("submit")
		return price_notice.send(self)


def flt_or_text(value):
	return flt(value, 2) if isinstance(value, int | float) else (value or "")
