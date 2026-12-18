"""Change a plan's package or frequency from the next billing period (spec 061 Phase 6).

The customer picks, sees the new price and visits, and confirms. The new plan rows wait on the Subscription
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
	plan_access,
	property_quotation,
	visit_changes,
)
from portal.services.area_pricing import FREQUENCIES, VISITS_PER_MONTH
from portal.services.offer_pricing import ADD_ON_GROUP
from portal.services.visit_budget import VISITS_FIELD

# Plain text: the daily job finds the visits it skipped by this start
REASON_PREFIX = "Your plan changes from"
PLAN_LINK = "/portal/account/plan"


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
	return {"package": get_row_item(row), "frequency": frequency}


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


def get_new_rows(subscription, package: str, frequency: str) -> list[dict]:
	if frequency not in FREQUENCIES:
		frappe.throw(_("Choose weekly or every two weeks."), ChangeNotAllowed)
	interval = offer_subscription.get_plan_interval(subscription.plans[0].plan)
	try:
		lines = property_quotation.get_lines(get_address(subscription), package, frequency, [])
	except property_quotation.PropertyNotPriced:
		frappe.throw(_("We cannot price that plan online. Please contact us."), ChangeNotAllowed)
	rows, _once_off = offer_subscription.get_plan_rows(lines, interval)
	return rows + get_kept_rows(subscription)


def get_effective_date(subscription):
	return plan_access.get_next_period_start(subscription)


def get_options(subscription_name: str, customer: str) -> dict:
	"""The packages for each frequency with their price a month, and what the plan is now."""
	subscription = plan_access.get_owned_subscription(subscription_name, customer)
	current = get_current(subscription)
	address = get_address(subscription)
	choices = []
	for frequency in FREQUENCIES:
		for package in property_quotation.get_property_prices(address, frequency)["packages"]:
			if package["isQuote"]:
				continue
			choices.append(
				{
					"package": package["id"],
					"name": package["name"],
					"frequency": frequency,
					"visitsPerMonth": package["visitsPerMonth"],
					"perMonth": flt(package["perMonth"]),
					"isCurrent": package["id"] == current["package"] and frequency == current["frequency"],
				}
			)
	return {
		**get_summary(subscription),
		"effectiveOn": str(get_effective_date(subscription)),
		"effectiveOnText": plan_access.get_date_text(get_effective_date(subscription)),
		"choices": choices,
	}


def get_summary(subscription) -> dict:
	return {
		"subscription": subscription.name,
		"property": plan_access.get_property_text(subscription),
		"perMonthNow": flt(plan_access.get_monthly_price(subscription), 2),
	}


def get_preview(subscription_name: str, customer: str, package: str, frequency: str) -> dict:
	subscription = plan_access.get_owned_subscription(subscription_name, customer)
	rows = get_new_rows(subscription, package, frequency)
	effective = get_effective_date(subscription)
	return {
		**get_summary(subscription),
		"package": package,
		"frequency": frequency,
		"perMonthAfter": flt(plan_access.get_rows_price(rows, customer), 2),
		"visitsPerMonth": VISITS_PER_MONTH[frequency],
		"effectiveOn": str(effective),
		"effectiveOnText": plan_access.get_date_text(effective),
	}


def change(subscription_name: str, customer: str, package: str, frequency: str) -> dict:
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
	current = get_current(subscription)
	if (package, frequency) == (current["package"], current["frequency"]):
		frappe.throw(_("That is your plan already."), ChangeNotAllowed)
	rows = get_new_rows(subscription, package, frequency)
	effective = get_effective_date(subscription)
	subscription.update({"custom_pending_change": json.dumps(rows), "custom_pending_change_from": effective})
	subscription.save(ignore_permissions=True)
	skip_visits_from(subscription, effective)
	preview = get_preview(subscription_name, customer, package, frequency)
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
		PLAN_LINK,
		("Subscription", subscription.name),
		is_once=False,
		whatsapp_values={
			"plan": _("{0} visits a month, {1} a month").format(
				preview["visitsPerMonth"], plan_access.get_money_text(preview["perMonthAfter"])
			),
			"from_date": preview["effectiveOnText"],
			"link": message_blocks.get_portal_link(PLAN_LINK),
		},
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
	"""Writes the new rows in and makes the visits of the new plan. Returns the new visits."""
	from portal.services import visit_schedule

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
	return visit_schedule.create_visits_for_subscription(
		subscription.name, is_announced=False, replacing=tuple(replaced)
	)
