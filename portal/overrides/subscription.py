import frappe
from erpnext.accounts.doctype.subscription.subscription import InvoiceCancelled, Subscription
from frappe import _
from frappe.utils import getdate, nowdate


class EvergroSubscription(Subscription):
	"""ERPNext v15.121.3 fails to cancel an active subscription in Desk: it compares nowdate() (text) with
	current_invoice_start (a date). Only cancel_subscription changes. Remove this when ERPNext fixes it (spec 006)."""

	@frappe.whitelist()
	def cancel_subscription(self) -> None:
		if self.status == "Cancelled":
			frappe.throw(_("subscription is already cancelled."), InvoiceCancelled)

		to_generate_invoice = (
			self.status == "Active"
			and self.generate_invoice_at != "Beginning of the current subscription period"
		)
		self.status = "Cancelled"
		self.cancelation_date = getdate(nowdate())

		if to_generate_invoice and self.cancelation_date >= getdate(self.current_invoice_start):
			self.generate_invoice(self.current_invoice_start, self.cancelation_date)

		self.save()
