"""What a plan bills and what its crew does, read without saving anything, so two shapes of one plan can be compared
(spec 070 Phase 5)."""

import frappe
from frappe.utils import flt

from portal.services import offer_subscription, package_options, package_price, referrals, visit_tasks
from portal.services.visit_budget import VISITS_FIELD, VisitBudget

MONEY = ("total", "discount", "grand_total", "rounded_total", "referral", "visit_revenue")


def get_figures(name: str) -> dict:
	"""The next invoice at full service, the referral amount, and a visit's revenue, tasks and frequency. A pause is
	left out, or a paused plan would only show its fee."""
	subscription = frappe.get_doc("Subscription", name)
	subscription.custom_paused_from = None
	invoice = make_unsaved_invoice(subscription)
	day = package_price.get_reading_date(subscription)
	return {
		"total": flt(invoice.total, 2),
		"discount": flt(invoice.discount_amount, 2),
		"grand_total": flt(invoice.grand_total, 2),
		"rounded_total": flt(invoice.rounded_total, 2),
		"referral": flt(referrals.get_standard_visit_total(subscription), 2),
		"visit_revenue": get_visit_revenue(subscription, day),
		"visits": get_visits_a_month(subscription),
		"tasks": sorted(visit_tasks.get_tasks(name, day)),
	}


def make_unsaved_invoice(subscription):
	"""The invoice ERPNext's `create_invoice` makes, up to its save: the same lines, discounts and hooks."""
	invoice = frappe.new_doc("Sales Invoice")
	invoice.update(
		{
			"company": subscription.company or frappe.defaults.get_global_default("company"),
			"customer": subscription.party,
			"set_posting_time": 1,
			"posting_date": subscription.current_invoice_start,
			"currency": frappe.db.get_value("Subscription Plan", subscription.plans[0].plan, "currency"),
			"subscription": subscription.name,
			"from_date": subscription.current_invoice_start,
			"to_date": subscription.current_invoice_end,
			"additional_discount_percentage": flt(subscription.additional_discount_percentage),
			"discount_amount": flt(subscription.additional_discount_amount),
			"apply_discount_on": subscription.apply_additional_discount or "Grand Total",
		}
	)
	for item in subscription.get_items_from_plans(subscription.plans):
		invoice.append("items", item)
	if subscription.sales_tax_template:
		invoice.taxes_and_charges = subscription.sales_tax_template
		invoice.set_taxes()
	invoice.flags.ignore_mandatory = True
	invoice.set_missing_values()
	invoice.run_method("before_validate")
	invoice.calculate_taxes_and_totals()
	return invoice


def get_visit_revenue(subscription, day) -> float:
	visit = frappe.new_doc("Service Visit")
	visit.update({"customer": subscription.party, "subscription": subscription.name, "scheduled_date": day})
	budget = VisitBudget(visit)
	return flt(sum(budget.get_revenue_per_visit(row) for row in budget.get_plan_rows()), 2)


def get_visits_a_month(subscription) -> int:
	"""An older plan billed every week says one visit, the one its invoice covers."""
	return max(get_row_visits(row.plan) for row in subscription.plans)


def get_row_visits(plan: str) -> int:
	item, visits = frappe.db.get_value("Subscription Plan", plan, ["item", VISITS_FIELD])
	is_sold = package_options.is_sold_item(item)
	return (visits or 0) * (1 if is_sold else offer_subscription.get_invoices_a_month(plan))


def get_month_lines(subscription) -> list[dict]:
	"""Each plan row as one month bills it: the invoice's two-decimal rate times the row's quantity."""
	months = offer_subscription.get_months_per_invoice(subscription.name)
	unpaused = frappe.get_doc("Subscription", subscription.name)
	unpaused.custom_paused_from = None
	return [
		{"item": item["item_code"], "amount": flt(flt(item["rate"], 2) * flt(item["qty"]) / months, 2)}
		for item in unpaused.get_items_from_plans(unpaused.plans)
	]


def get_differences(old: dict, new: dict, is_same_work: bool = True) -> list[str]:
	"""The names of the figures that differ. `is_same_work` false leaves out the tasks, for a plan whose old tasks were
	never the package's."""
	names = [*MONEY, "visits", *(["tasks"] if is_same_work else [])]
	return [name for name in names if old[name] != new[name]]
