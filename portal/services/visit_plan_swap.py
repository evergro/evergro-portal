"""A business that pays per visit changes between every week and every two weeks (spec 076). Staff change the plan on the
Subscription's row, and saving it keeps the price of a visit and sets the length of the next period."""

import frappe
from frappe.utils import add_days, flt

from portal.services import offer_subscription, package_options, package_price, plan_change
from portal.services.area_pricing import VISITS_PER_MONTH


def follow_swap(subscription) -> None:
	"""Subscription validate. The period on the form is the next one to bill, so nothing already billed changes."""
	before = subscription.get_doc_before_save()
	# A change with its own prices and period (the portal, the move to packages) has set this flag
	if not before or subscription.flags.is_plan_change_told:
		return
	old, new = get_visit_item(before), get_visit_item(subscription)
	if not old or not new or old == new or not is_same_package(old, new):
		return
	copy_price(subscription, old, new)
	start = subscription.current_invoice_start
	# ERPNext reads the old end, and works the new one out from the plan's rows
	subscription.current_invoice_end = add_days(start, -1)
	subscription.current_invoice_end = subscription.get_current_invoice_end(start)
	# They agreed it with us, and the message would name a price a month
	subscription.flags.is_plan_change_told = True


def get_visit_item(subscription) -> str | None:
	"""The package Item of a plan paid per visit, or None."""
	for row in subscription.plans:
		item = plan_change.get_row_item(row)
		if package_options.is_sold_item(item) and offer_subscription.get_invoices_a_month(row.plan) > 1:
			return item
	return None


def is_same_package(old: str, new: str) -> bool:
	"""The same package at another frequency. Another package has a price of its own."""
	options = {row.item: (row.package, row.is_hand_priced) for row in package_options.get_options()}
	return options[old] == options[new]


def copy_price(subscription, old: str, new: str) -> None:
	"""A visit costs what it costs now. The monthly GreenCare inside a price does not follow the visits."""
	customer, address = subscription.party, subscription.custom_service_address
	day = package_price.get_reading_date(subscription)
	price = package_price.get(old, customer, address, day)
	share = (
		VISITS_PER_MONTH[package_options.get_frequency(new)]
		/ VISITS_PER_MONTH[package_options.get_frequency(old)]
	)
	visit_amount = flt(price.custom_visit_amount)
	rate = flt(flt(price.price_list_rate) - visit_amount + visit_amount * share, 2)
	start = package_price.get_price_start(subscription.current_invoice_start)
	current = package_price.find(new, customer, address, start)
	if current and flt(current.price_list_rate, 2) == rate:
		return
	source = frappe.db.get_value("Item Price", price.name, ["custom_reason", "note"], as_dict=True)
	package_price.set_price(
		new,
		customer,
		address,
		rate,
		visit_amount=visit_amount * share,
		referral_base=flt(price.custom_referral_base) * share,
		extra_item=price.custom_extra_item,
		valid_from=start,
		reason=source.custom_reason or "",
		basis=source.note or "",
	)
