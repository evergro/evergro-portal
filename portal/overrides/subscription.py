import frappe
from erpnext.accounts.doctype.subscription.subscription import InvoiceCancelled, Subscription
from frappe import _
from frappe.utils import getdate, nowdate

from portal.services import properties


class EvergroSubscription(Subscription):
	"""Checks the Service Address (spec 008), and works around ERPNext v15.121.3 failing to cancel an active
	subscription in Desk: it compares nowdate() (text) with current_invoice_start (a date). Remove the
	cancel_subscription copy when ERPNext fixes it (spec 006)."""

	def validate(self) -> None:
		super().validate()
		properties.validate_service_address(self)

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
