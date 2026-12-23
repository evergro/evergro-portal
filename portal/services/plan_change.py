"""Change a plan's package or frequency from the next billing period (spec 061 Phase 6, spec 065).

An accepted upgrade quote calls `change` (see `plan_upgrade`). The new plan rows wait on the Subscription
(`custom_pending_change`) and a daily job writes them in the day before the period starts, so the invoice and the visit
generator both read the new plan from the first day. Add-ons stay as they are."""

import json

import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, getdate

from portal.services import (
	customer_notifications,
	message_blocks,
	offer_subscription,
	package_options,
	package_price,
	plan_access,
	property_quotation,
	visit_changes,
)
from portal.services.area_pricing import FREQUENCIES, VISITS_PER_MONTH
from portal.services.offer_pricing import ADD_ON_GROUP
from portal.services.visit_budget import VISITS_FIELD

# Plain text: the daily job finds the visits it skipped by this start
REASON_PREFIX = "Your plan changes from"


class ChangeNotAllowed(frappe.ValidationError):
	pass


def get_row_item(row) -> str:
	return frappe.get_cached_value("Subscription Plan", row.plan, "item")


def get_package_row(subscription):
	return next((row for row in subscription.plans if offer_subscription.is_package(get_row_item(row))), None)


def get_current(subscription) -> dict:
	row = get_package_row(subscription)
	if not row:
		frappe.throw(_("This plan was made by hand. Please contact us to change it."), ChangeNotAllowed)
	visits = cint(frappe.get_cached_value("Subscription Plan", row.plan, VISITS_FIELD))
	frequency = next((name for name, count in VISITS_PER_MONTH.items() if count == visits), None)
	return {"package": package_options.get_definition(get_row_item(row)), "frequency": frequency}


def get_address(subscription):
	address = frappe.get_doc("Address", subscription.custom_service_address)
	if not address.custom_lawn_verified:
		frappe.throw(
			_("We still need to check your lawn drawing. Please contact us to change your plan."),
			ChangeNotAllowed,
		)
	return address


def get_kept_rows(subscription) -> list[dict]:
	"""The add-on rows stay as they are."""
	return [
		{"plan": row.plan, "qty": cint(row.qty)}
		for row in subscription.plans
		if frappe.db.get_value("Item", get_row_item(row), "item_group") == ADD_ON_GROUP
	]


def get_new_line(subscription, package: str, frequency: str) -> dict:
	"""The new package's line, priced from the rate card on the verified drawing."""
	if frequency not in FREQUENCIES:
		frappe.throw(_("Choose weekly or every two weeks."), ChangeNotAllowed)
	try:
		lines = property_quotation.get_lines(get_address(subscription), package, frequency, [])
	except property_quotation.PropertyNotPriced:
		frappe.throw(_("We cannot price that plan online. Please contact us."), ChangeNotAllowed)
	return lines[0]


def get_new_rows(subscription, line: dict) -> list[dict]:
	interval = offer_subscription.get_plan_interval(subscription.plans[0].plan)
	rows, _once_off = offer_subscription.get_plan_rows([line], interval)
	return rows + get_kept_rows(subscription)


def get_new_price(subscription, line: dict) -> float | None:
	"""A month of the new plan: the new line at its quoted price and the add-ons the plan keeps. None when an add-on's
	price cannot be read."""
	kept = plan_access.get_rows_price(get_kept_rows(subscription), subscription)
	return None if kept is None else flt(flt(line["rate"]) + kept, 2)


def get_effective_date(subscription):
	return plan_access.get_next_period_start(subscription)


def get_summary(subscription) -> dict:
	return {
		"subscription": subscription.name,
		"property": plan_access.get_property_text(subscription),
		"perMonthNow": plan_access.get_monthly_price(subscription),
	}


def get_preview(
	subscription_name: str, customer: str, package: str, frequency: str, line: dict | None = None
) -> dict:
	subscription = plan_access.get_owned_subscription(subscription_name, customer)
	line = line or get_new_line(subscription, package, frequency)
	effective = get_effective_date(subscription)
	return {
		**get_summary(subscription),
		"package": package,
		"frequency": frequency,
		"perMonthAfter": get_new_price(subscription, line),
		"visitsPerMonth": VISITS_PER_MONTH[frequency],
		"effectiveOn": str(effective),
		"effectiveOnText": plan_access.get_date_text(effective),
	}


def change(
	subscription_name: str, customer: str, package: str, frequency: str, line: dict | None = None
) -> dict:
	"""`line` is an accepted quote's package line, whose price is then the one billed; else the rate card's."""
	subscription = plan_access.get_owned_subscription(subscription_name, customer)
	if subscription.cancel_at_period_end:
		frappe.throw(_("This plan is ending, so it cannot be changed."), ChangeNotAllowed)
	if subscription.get("custom_pending_change"):
		frappe.throw(
			_("You already have a change waiting. It starts on {0}.").format(
				plan_access.get_date_text(subscription.custom_pending_change_from)
			),
			ChangeNotAllowed,
		)
	# custom_price builds on this module
	from portal.services import custom_price

	if custom_price.is_custom(customer, subscription.custom_service_address):
		frappe.throw(custom_price.get_agreed_message(), ChangeNotAllowed)
	current = get_current(subscription)
	if (package, frequency) == (current["package"], current["frequency"]):
		frappe.throw(_("That is your plan already."), ChangeNotAllowed)
	line = line or get_new_line(subscription, package, frequency)
	rows = get_new_rows(subscription, line)
	effective = get_effective_date(subscription)
	# A different Item from the one billed now, so its price can start at once without changing this period's bill
	package_price.set_from_line(
		line,
		customer,
		subscription.custom_service_address,
		package_price.get_price_start(subscription.current_invoice_start),
	)
	subscription.update({"custom_pending_change": json.dumps(rows), "custom_pending_change_from": effective})
	subscription.save(ignore_permissions=True)
	skip_visits_from(subscription, effective)
	preview = get_preview(subscription_name, customer, package, frequency, line)
	send_scheduled(subscription, preview)
	return preview


def skip_visits_from(subscription, effective) -> None:
	"""Visits already made from the new period on are marked Skipped, never deleted; the new plan's visits replace them."""
	for name in frappe.get_all(
		"Service Visit",
		filters={
			"subscription": subscription.name,
			"status": "Upcoming",
			"scheduled_date": [">=", effective],
		},
		pluck="name",
		order_by="scheduled_date asc",
	):
		visit_changes.mark_skipped(
			name,
			f"{REASON_PREFIX} {plan_access.get_date_text(effective)}. The new plan makes its own visits.",
		)


def send_scheduled(subscription, preview: dict) -> None:
	customer_notifications.notify(
		subscription.party,
		"Plan Changed",
		_("Plan change confirmed"),
		_("Your plan at {0} changes on {1}. It will be {2} a month, with {3} visits a month.").format(
			preview["property"],
			preview["effectiveOnText"],
			plan_access.get_money_text(preview["perMonthAfter"]),
			preview["visitsPerMonth"],
		),
		plan_access.get_plan_link(subscription),
		("Subscription", subscription.name),
		is_once=False,
	)


def apply_due_changes() -> None:
	"""Daily job: the day before a change starts, so the invoice of its first day reads the new plan."""
	for name in frappe.get_all(
		"Subscription", filters={"custom_pending_change_from": ["is", "set"]}, pluck="name"
	):
		subscription = frappe.get_doc("Subscription", name)
		if getdate() >= add_days(getdate(subscription.custom_pending_change_from), -1):
			frappe.db.savepoint("plan_change")
			try:
				apply_change(subscription)
			except Exception:
				frappe.db.rollback(save_point="plan_change")
				frappe.log_error(title=f"Plan change not applied to {name}")


def apply_change(subscription) -> list[str]:
	"""Writes the new rows in and makes the visits of the new plan, if it makes any. Returns the new visits."""
	effective = getdate(subscription.custom_pending_change_from)
	rows = json.loads(subscription.custom_pending_change)
	replaced = frappe.get_all(
		"Service Visit",
		filters={
			"subscription": subscription.name,
			"status": "Skipped",
			"scheduled_date": [">=", effective],
			"reason": ["like", f"{REASON_PREFIX}%"],
		},
		pluck="name",
	)
	subscription.plans = []
	for row in rows:
		subscription.append("plans", row)
	subscription.update({"custom_pending_change": None, "custom_pending_change_from": None})
	# The customer was told when they confirmed
	subscription.flags.is_plan_change_told = True
	subscription.save(ignore_permissions=True)
	if not subscription.custom_create_service_visits:
		return []
	# A missing visit day must not undo the change of the bill
	return offer_subscription.make_first_visits(
		subscription.name, is_announced=False, replacing=tuple(replaced)
	)
