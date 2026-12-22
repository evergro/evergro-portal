"""How a new customer pays at sign-up (spec 043): R1 to save the card and the month on the first visit day, the first
month now, or a year now at the annual discount. Every amount comes from the sign-up's own lines and the same line
discounts the Sales Invoice hooks put on, so what the screen shows is what the invoice asks."""

import frappe
from frappe import _
from frappe.utils import flt, round_based_on_smallest_currency_fraction

from portal.services import first_invoice_discount, offer_subscription, once_off_order, sign_up_chase

SERVICE_DAY, MONTH, YEAR = "service_day", "month", "year"
CHOICES = (SERVICE_DAY, MONTH, YEAR)
MONTHS_IN_YEAR = offer_subscription.MONTHS_IN_YEAR
CARD_PAGE = "/portal/account/payments/card?first=1"
CHECKOUT = "/portal/account/payments/checkout?invoice={0}&first=1"
SETTINGS = "Evergro Portal Settings"


def get_valid_choice(value) -> str:
	if value in (None, ""):
		return SERVICE_DAY
	if value not in CHOICES:
		frappe.throw(_("Choose how you want to pay."), frappe.ValidationError)
	return value


def get_interval(choice: str) -> str:
	"""The billing interval of the Subscription Plans the choice needs (Decision 4)."""
	return offer_subscription.YEAR if choice == YEAR else offer_subscription.MONTH


def get_year_working(lines: list[dict], once_off: list[str], percents: dict, months: int) -> dict:
	"""The year upfront as the invoice works it out: the months' total, less the annual discount, less the offer's
	first-month discount (spec 048 Decision 2)."""
	rows = [
		(line["item_code"], line["rate"], line["qty"]) for line in lines if line["item_code"] not in once_off
	]
	parts = first_invoice_discount.get_year_parts(rows, percents, months)
	exact = flt(parts["total"] - parts["annualDiscount"] - parts["offerDiscount"], 2)
	amount = get_rounded(exact)
	# The invoice's own rounding adjustment, so the lines on the screen add up to what is paid
	return {"months": months, **parts, "rounding": flt(amount - exact, 2), "amount": amount}


def get_invoice_total(lines: list[dict], once_off: list[str], percents: dict, months: int) -> float:
	"""What ERPNext's first invoice of these lines asks, with the same discounts the Sales Invoice hooks put on, rounded
	as the invoice rounds its total."""
	if months > 1:
		return get_year_working(lines, once_off, percents, months)["amount"]
	lines = [line for line in lines if line["item_code"] not in once_off]
	total = 0.0
	for line in lines:
		item = frappe._dict(rate=flt(line["rate"]))
		if percents.get(line["item_code"]):
			first_invoice_discount.set_line_discount(item, percents[line["item_code"]])
		total += flt(item.rate * line["qty"], 2)
	return get_rounded(total)


def get_rounded(total: float) -> float:
	if frappe.db.get_single_value("Global Defaults", "disable_rounded_total"):
		return flt(total, 2)
	company = frappe.defaults.get_global_default("company")
	currency = frappe.get_cached_value("Company", company, "default_currency") if company else "ZAR"
	return round_based_on_smallest_currency_fraction(total, currency, 2)


def get_card_check_amount() -> float:
	return flt(frappe.db.get_single_value(SETTINGS, "card_check_amount"))


def get_choices(lines: list[dict], once_off: list[str], percents: dict, is_free_cut: bool = False) -> dict:
	"""The three amounts of Start your plan, and what the year saves against twelve monthly invoices (Decision 15).
	`is_free_cut`: the offer's only first-month discount is a free first cut, so the screen may call it that (spec 048)."""
	month = get_invoice_total(lines, once_off, percents, 1)
	full_month = get_invoice_total(lines, once_off, {}, 1)
	per_month = flt(sum(line["qty"] * line["rate"] for line in lines if line["item_code"] not in once_off), 2)
	working = get_year_working(lines, once_off, percents, MONTHS_IN_YEAR)
	year = working["amount"]
	card_check = get_card_check_amount()
	return {
		"perMonth": per_month,
		# The same rand the year's working takes off; the month's invoice then rounds its total to the rand
		"firstCutFree": working["offerDiscount"] if is_free_cut else 0,
		"yearWorking": {**working, "perMonth": per_month, "isFreeCut": is_free_cut},
		"onceOffTotal": flt(
			sum(line["qty"] * line["rate"] for line in lines if line["item_code"] in once_off), 2
		),
		"annualPercent": first_invoice_discount.get_annual_percent(),
		"choices": [
			{"id": SERVICE_DAY, "amountNow": card_check, "saving": 0},
			{"id": MONTH, "amountNow": month, "saving": 0},
			{
				"id": YEAR,
				"amountNow": year,
				"saving": max(0, flt(month + (MONTHS_IN_YEAR - 1) * full_month - year, 2)),
			},
		],
	}


def make_first_invoice(subscription: str) -> str:
	"""ERPNext's own run for the first visit day, now: it makes the first period's invoice and moves the subscription
	to the next period, so the day itself makes no second invoice (Decision 3). A guest cannot write invoices, so the
	run is the system's."""
	with once_off_order.as_system_user():
		doc = frappe.get_doc("Subscription", subscription)
		doc.process(posting_date=doc.current_invoice_start)
	invoice = frappe.db.get_value(
		"Sales Invoice", {"subscription": subscription, "docstatus": 1}, "name", order_by="creation desc"
	)
	if not invoice:
		frappe.throw(_("The first invoice of {0} was not made.").format(subscription))
	return invoice


def get_payment_result(choice: str, subscription: str, redirect: str) -> dict:
	"""Where the new customer goes next and what they pay there."""
	if choice == SERVICE_DAY:
		return {
			"payment": choice,
			"invoice": None,
			"amountNow": get_card_check_amount(),
			"redirect": redirect,
		}
	invoice = make_first_invoice(subscription)
	return {
		"payment": choice,
		"invoice": invoice,
		"amountNow": flt(frappe.db.get_value("Sales Invoice", invoice, "outstanding_amount")),
		"redirect": CHECKOUT.format(invoice),
	}


def get_finish_sign_up(customer: str) -> dict:
	"""What the Finish your sign-up screen shows: what is owed now and where to pay it. An unpaid first invoice means
	the customer chose the month or the year, otherwise they owe the R1 card check (spec 043)."""
	if sign_up_chase.is_cancelled(customer):
		return {"invoice": None, "amountNow": 0, "redirect": "", "isCancelled": True}
	invoice = frappe.db.get_value(
		"Sales Invoice",
		{"customer": customer, "docstatus": 1, "outstanding_amount": [">", 0]},
		["name", "outstanding_amount"],
		as_dict=True,
		order_by="creation asc",
	)
	if invoice:
		return {
			"invoice": invoice.name,
			"amountNow": invoice.outstanding_amount,
			"redirect": CHECKOUT.format(invoice.name),
			"isCancelled": False,
		}
	return {
		"invoice": None,
		"amountNow": get_card_check_amount(),
		"redirect": CARD_PAGE,
		"isCancelled": False,
	}
