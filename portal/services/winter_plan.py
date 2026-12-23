"""A plan that is weekly in summer and every two weeks in winter (spec 076). It changes at the start of a billing period, at
the same price a visit, so no invoice covers a part of each."""

import json

import frappe
from frappe.utils import add_days, flt, getdate

from portal.services import (
	offer_subscription,
	package_options,
	package_price,
	plan_change,
	properties,
	rate_card,
)
from portal.services.area_pricing import SETTINGS, VISITS_PER_MONTH

FIELD = "custom_is_biweekly_in_winter"
WINTER, SUMMER = "Fortnightly", "Weekly"


def switch_plans() -> None:
	"""Daily job. One plan's failure is logged and the others go on."""
	filters = {FIELD: 1, "status": ["in", properties.RUNNING_STATUSES], "cancel_at_period_end": 0}
	for name in frappe.get_all("Subscription", filters=filters, pluck="name", order_by="name asc"):
		frappe.db.savepoint("winter_plan")
		try:
			switch(frappe.get_doc("Subscription", name))
		except Exception:
			frappe.db.rollback(save_point="winter_plan")
			frappe.log_error(title=f"Winter plan not changed for {name}")


def is_winter(day) -> bool:
	"""Also when the winter crosses New Year. With a date empty there is no winter."""
	settings = frappe.get_cached_doc(SETTINGS)
	if not settings.winter_starts_on or not settings.winter_ends_on:
		return False
	first, last, today = (
		(getdate(date).month, getdate(date).day)
		for date in (settings.winter_starts_on, settings.winter_ends_on, day)
	)
	return first <= today <= last if first <= last else today >= first or today <= last


def switch(subscription) -> bool:
	"""ERPNext moves `current_invoice_start` on when it bills, so that period is the next one and nothing of it is billed
	yet. A plan already right, or with a change waiting, is left alone."""
	start = getdate(subscription.current_invoice_start)
	item = rate_card.get_sold_item(subscription)
	frequency = WINTER if is_winter(start) else SUMMER
	if not item or subscription.get("custom_pending_change"):
		return False
	if package_options.get_frequency(item) == frequency:
		return False
	new_item = get_twin(item, frequency)
	copy_price(subscription, item, new_item, frequency)
	rows = get_rows(subscription, item, new_item, frequency)
	subscription.update({"custom_pending_change": json.dumps(rows), "custom_pending_change_from": start})
	plan_change.skip_visits_from(subscription, start)
	plan_change.apply_change(subscription)
	set_period(subscription, start)
	return True


def get_twin(item: str, frequency: str) -> str:
	"""The same package at the other frequency: a yard for a yard and a property for a property."""
	options = package_options.get_options()
	own = next(row for row in options if row.item == item)
	return next(
		row.item
		for row in options
		if (row.package, row.frequency, row.is_hand_priced) == (own.package, frequency, own.is_hand_priced)
	)


def copy_price(subscription, item: str, new_item: str, frequency: str) -> None:
	"""A visit costs what it costs now. The monthly GreenCare inside a price does not follow the visits."""
	customer, address = subscription.party, subscription.custom_service_address
	price = package_price.get(item, customer, address, package_price.get_reading_date(subscription))
	share = VISITS_PER_MONTH[frequency] / VISITS_PER_MONTH[package_options.get_frequency(item)]
	visit_amount = flt(price.custom_visit_amount)
	old = frappe.db.get_value("Item Price", price.name, ["custom_reason", "note"], as_dict=True)
	package_price.set_price(
		new_item,
		customer,
		address,
		flt(price.price_list_rate) - visit_amount + visit_amount * share,
		visit_amount=visit_amount * share,
		referral_base=flt(price.custom_referral_base) * share,
		extra_item=price.custom_extra_item,
		reason=old.custom_reason or "",
		basis=old.note or "",
	)


def get_rows(subscription, item: str, new_item: str, frequency: str) -> list[dict]:
	rows = []
	for row in subscription.plans:
		plan = row.plan
		if plan_change.get_row_item(row) == item:
			interval = offer_subscription.get_plan_interval(plan)
			plan = offer_subscription.get_plan(new_item, VISITS_PER_MONTH[frequency], interval)
		rows.append({"plan": plan, "qty": row.qty})
	return rows


def set_period(subscription, start) -> None:
	"""A plan paid per visit now bills one or two weeks at a time. ERPNext works the end out from the plan's rows."""
	subscription.reload()
	subscription.current_invoice_end = add_days(start, -1)
	subscription.update_subscription_period(start)
	subscription.save(ignore_permissions=True)
