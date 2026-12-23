import frappe
from erpnext.accounts.doctype.subscription.subscription import (
	InvoiceCancelled,
	Subscription,
	get_prorata_factor,
)
from frappe import _
from frappe.utils import cint, getdate, nowdate

from portal.services import (
	first_invoice_discount,
	offer_subscription,
	package_options,
	plan_access,
	plan_end,
	plan_pause,
	price_guard,
	pricing,
	properties,
	subscription_discount,
	visit_plan_swap,
	zone_properties,
)
from portal.services.visit_budget import VISITS_FIELD

price_guard.apply()


def set_package_line(item: dict, plan: str) -> None:
	"""ERPNext would fill the list price from the customer's newest Item Price, which may be another property's, and
	show the difference as a discount. The price is a month's, so a plan paid per visit bills its share (spec 076). The
	description says what one line covers (spec 070)."""
	item["rate"] = item["rate"] / offer_subscription.get_invoices_a_month(plan)
	item["price_list_rate"] = item["rate"]
	visits = frappe.get_cached_value("Subscription Plan", plan, VISITS_FIELD)
	name = frappe.get_cached_value("Item", item["item_code"], "item_name")
	is_per_visit = offer_subscription.get_invoices_a_month(plan) > 1
	item["description"] = (
		_("{0}, 1 visit").format(name) if is_per_visit else _("{0}, {1} visits a month").format(name, visits)
	)


class EvergroSubscription(Subscription):
	"""Checks the Service Address (spec 008), and works around ERPNext v15.121.3 failing to cancel an active
	subscription in Desk: it compares nowdate() (text) with current_invoice_start (a date). Remove the
	cancel_subscription copy when ERPNext fixes it (spec 006)."""

	def onload(self) -> None:
		"""The form says what is missing before visits can be made (spec 073)."""
		if self.party_type == "Customer" and self.status in properties.RUNNING_STATUSES:
			self.set_onload("missing_for_visits", zone_properties.get_missing_for(self))

	def validate(self) -> None:
		super().validate()
		properties.validate_service_address(self)
		subscription_discount.assert_allowed(self)
		visit_plan_swap.follow_swap(self)

	def get_items_from_plans(self, plans, prorate: int = 0) -> list[dict]:
		"""ERPNext reads a price list plan's first Item Price, whatever its unit or dates. The portal's reader takes the
		price in the item's unit valid on the period's first day (spec 028, decisions #57). A yearly plan's row holds a
		month's quantity, so its invoice bills twelve of them (spec 043 Decision 4)."""
		fee = plan_pause.get_fee_line(self)
		if fee:
			# A paused month bills only the pause fee (spec 061 Decision 31)
			return [fee]
		items = super().get_items_from_plans(plans, prorate)
		factor = self.get_prorate_factor() if prorate else 1
		for plan, item in zip(plans, items, strict=True):
			rate = pricing.get_plan_rate(
				plan.plan, self.current_invoice_start, self.party, self.get("custom_service_address")
			)
			if rate is not None:
				item["rate"] = rate * factor
			item["qty"] = plan.qty * offer_subscription.get_plan_months(plan.plan)
			if package_options.is_sold_item(item["item_code"]):
				set_package_line(item, plan.plan)
		return items

	def create_invoice(self, *args, **kwargs):
		"""The invoice's after_insert hook clears the first-invoice percents in the database; ERPNext's `process` then
		saves this document, which would write the old percents back from memory and give every next invoice the
		offer again (found in spec 043)."""
		invoice = super().create_invoice(*args, **kwargs)
		for row in self.plans:
			row.set(first_invoice_discount.FIELD, 0)
		return invoice

	def can_generate_new_invoice(self, posting_date=None) -> bool:
		"""A plan that is ending bills nothing for the next period, even on that period's first day (spec 061)."""
		if self.cancel_at_period_end and getdate(self.current_invoice_start) > plan_access.get_paid_until(
			self
		):
			return False
		return super().can_generate_new_invoice(posting_date)

	def get_prorate_factor(self) -> float:
		# The same factor ERPNext works out in get_items_from_plans
		is_at_start = self.generate_invoice_at in (
			"Beginning of the current subscription period",
			"Days before the current subscription period",
		)
		return get_prorata_factor(self.current_invoice_end, self.current_invoice_start, cint(is_at_start))

	@frappe.whitelist()
	def cancel_subscription(self, skip_all_visits: int = 0) -> None:
		"""`skip_all_visits`: staff stop every upcoming visit now; otherwise the paid month is served (spec 067)."""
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
		plan_end.end_visits(self, cint(skip_all_visits))
