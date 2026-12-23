"""Premium's birthday month: 50% off the visit lines of the invoice whose period starts in the birthday month (spec 033
Decisions 6 to 9). A line discount, because the subscription's own discount is the referral's and subscription invoices
skip Pricing Rules. GreenCare and add-ons keep their price."""

import frappe
from frappe.utils import add_days, add_months, date_diff, getdate, nowdate

from portal.services import first_invoice_discount, offer_catalogue, offer_subscription, package_options

PREMIUM = "PKG-PREMIUM"
PERCENT = 50
MONTHS_OF_SERVICE = 6
SETTINGS = "Evergro Portal Settings"
# frappe_paystack spec 008 pauses the service at this many days overdue; its setting wins when one exists
DEFAULT_LATE_DAYS = 14


def apply_birthday_discount(invoice, method=None) -> None:
	"""Sales Invoice before_validate, after the first-invoice discounts, which it combines with."""
	if (
		not invoice.is_new()
		or invoice.get("amended_from")
		or not invoice.get("subscription")
		or not invoice.get("from_date")
	):
		return
	subscription = frappe.get_doc("Subscription", invoice.subscription)
	months = offer_subscription.get_months_per_invoice(subscription.name)
	if not is_birthday_invoice(subscription, getdate(invoice.from_date), months):
		return
	visit_items = get_visit_items()
	for item in invoice.items:
		if item.item_code in visit_items:
			share = first_invoice_discount.get_line_share(subscription, item.item_code, invoice.from_date)
			# A yearly invoice holds the birthday month: one month's worth of it (spec 043 Decision 10)
			first_invoice_discount.add_line_discount(item, PERCENT / months, share)


def is_birthday_invoice(subscription, period_start, months: int = 1) -> bool:
	birthday = get_birthday(subscription.party)
	is_in_period = months >= offer_subscription.MONTHS_IN_YEAR or (
		birthday and birthday.month == period_start.month
	)
	return bool(birthday and is_in_period and is_eligible(subscription, period_start))


def is_eligible(subscription, period_start) -> bool:
	"""Premium, at least six months old at the period's start, and no invoice paid more than the pause days late."""
	if not has_premium(subscription):
		return False
	window_start = add_months(period_start, -MONTHS_OF_SERVICE)
	if getdate(subscription.start_date) > window_start:
		return False
	return not has_late_invoice(subscription.name, window_start, period_start)


def has_premium(subscription) -> bool:
	"""A home's Premium. A business package has an agreed price and no birthday."""
	items = [frappe.get_cached_value("Subscription Plan", row.plan, "item") for row in subscription.plans]
	return any(
		package_options.get_definition(item) == PREMIUM and not package_options.is_hand_priced(item)
		for item in items
	)


def get_birthday(customer: str):
	"""The first portal user of the customer with a birthday (Decision 7)."""
	users = frappe.get_all(
		"Portal User", filters={"parent": customer, "parenttype": "Customer"}, pluck="user", order_by="idx"
	)
	for user in users:
		birthday = frappe.db.get_value("User", user, "birth_date")
		if birthday:
			return getdate(birthday)
	return None


def get_late_days() -> int:
	if frappe.db.exists("DocType", "Paystack Gateway Setting"):
		days = frappe.db.get_value("Paystack Gateway Setting", {}, "service_pause_days")
		if days:
			return int(days)
	return DEFAULT_LATE_DAYS


def has_late_invoice(subscription: str, window_start, period_start) -> bool:
	invoices = frappe.get_all(
		"Sales Invoice",
		filters={
			"subscription": subscription,
			"docstatus": 1,
			"is_return": 0,
			"due_date": ["between", [window_start, add_days(period_start, -1)]],
		},
		fields=["name", "due_date", "outstanding_amount"],
	)
	late_days = get_late_days()
	return any(date_diff(get_paid_date(invoice), invoice.due_date) > late_days for invoice in invoices)


def get_paid_date(invoice):
	"""The day the invoice was settled, or today while something is still owed."""
	if invoice.outstanding_amount > 0:
		return getdate(nowdate())
	dates = frappe.get_all(
		"Payment Ledger Entry",
		filters={
			"against_voucher_type": "Sales Invoice",
			"against_voucher_no": invoice.name,
			"voucher_no": ["!=", invoice.name],
			"delinked": 0,
		},
		pluck="posting_date",
		order_by="posting_date desc",
		limit=1,
	)
	return getdate(dates[0]) if dates else getdate(invoice.due_date)


def get_visit_items() -> set[str]:
	"""The lines a visit costs: the standard visit group (Maintenance Services), beds and the call-out top-up."""
	group = frappe.db.get_single_value(SETTINGS, "referral_item_group")
	items = set(frappe.get_all("Item", filters={"item_group": group}, pluck="name")) if group else set()
	return items | {"SVC-BEDS", offer_catalogue.CALL_OUT_ITEM, *package_options.get_sold_items()}


def get_birthday_month(customer: str) -> dict | None:
	"""Home, in the month before: the birthday month and its percent when a running Premium plan will get it."""
	birthday = get_birthday(customer)
	next_month = add_months(getdate(nowdate()), 1)
	if not birthday or birthday.month != next_month.month:
		return None
	for subscription in get_running_subscriptions(customer):
		period_start = get_period_start_in(subscription, next_month)
		if period_start and is_eligible(subscription, period_start):
			return {"month": period_start.strftime("%B"), "percent": PERCENT}
	return None


def get_running_subscriptions(customer: str) -> list:
	from portal.services.properties import RUNNING_STATUSES

	names = frappe.get_all(
		"Subscription",
		filters={"party_type": "Customer", "party": customer, "status": ["in", RUNNING_STATUSES]},
		pluck="name",
	)
	return [frappe.get_doc("Subscription", name) for name in names]


def get_period_start_in(subscription, month_day):
	"""The start of the subscription's monthly period that falls in the month of `month_day`."""
	start = getdate(subscription.current_invoice_start or subscription.start_date)
	for months in range(0, 3):
		day = add_months(start, months)
		if (day.year, day.month) == (month_day.year, month_day.month):
			return day
	return None
