"""Upgrade a yard maintenance plan through its quote page (spec 065).

The customer asks for an upgrade, and the server makes (or reuses) a quote of the property that offers only the plans
that cost more a month than today's. The customer picks and accepts on the existing quote page (spec 035). Accepting
changes the plan from the next period start (`plan_change`), never a second Subscription. There is no downgrade."""

import frappe
from frappe import _
from frappe.utils import cint, flt

from portal.services import (
	custom_price,
	offer_pricing,
	offer_subscription,
	once_off_order,
	package_options,
	plan_access,
	plan_change,
	plan_pause,
	properties,
	property_quotation,
	quote_approval,
	quote_choices,
	quote_link,
)
from portal.services.area_pricing import FREQUENCIES, VISITS_PER_MONTH


class UpgradeNotAllowed(frappe.ValidationError):
	pass


def get_problem(subscription) -> str | None:
	"""Why this plan cannot be upgraded, in words for the customer, or None. Needs no pricing, so a property page can ask
	for every plan."""
	if not plan_change.get_package_row(subscription):
		return _("Only a yard maintenance plan can be upgraded.")
	if subscription.cancel_at_period_end:
		return _("This plan is ending, so it cannot be upgraded.")
	if subscription.get("custom_pending_change"):
		return _("You already have a change waiting.")
	if plan_pause.has_pause_ahead(subscription):
		return _("This plan is paused.")
	if custom_price.is_custom(subscription.party, subscription.get("custom_service_address")):
		return custom_price.get_agreed_message()
	address = frappe.get_cached_doc("Address", subscription.get("custom_service_address"))
	if not address.custom_lawn_verified:
		return _("We still need to check your lawn drawing.")
	current = plan_change.get_current(subscription)
	if (current["package"], current["frequency"]) == (offer_pricing.PREMIUM, FREQUENCIES[0]):
		return _("You are on our top plan.")
	return None


def can_upgrade(subscription) -> bool:
	return get_problem(subscription) is None


def get_dearer_options(subscription, address) -> tuple[float, list[tuple[str, str, float]]]:
	"""The price a month of the package the customer has now, and (package, frequency, price) of every plan that costs
	more: the current frequency first, the cheapest first."""
	current = plan_change.get_current(subscription)
	now = get_current_price(subscription)
	prices = {name: property_quotation.get_property_prices(address, name) for name in FREQUENCIES}
	options = [
		(package["id"], name, flt(package["perMonth"]))
		for name in FREQUENCIES
		for package in prices[name]["packages"]
		if not package["isQuote"] and flt(package["perMonth"]) > now
	]
	return now, sorted(options, key=lambda option: (option[1] != current["frequency"], option[2]))


def get_current_price(subscription) -> float:
	"""What the customer pays a month for the package now, without add-ons: their own price, not today's rate card."""
	kept = plan_change.get_kept_rows(subscription)
	rows = [
		{"plan": row.plan, "qty": row.qty}
		for row in subscription.plans
		if {"plan": row.plan, "qty": row.qty} not in kept
	]
	now = plan_access.get_rows_price(rows, subscription)
	if now is None:
		frappe.throw(_("We cannot price that plan online. Please contact us."), UpgradeNotAllowed)
	return flt(now, 2)


def get_link(subscription_name: str, customer: str) -> dict:
	"""The `/quote/<name>?key=<key>` link of the upgrade quote of this plan. Another customer's plan reads as missing."""
	subscription = plan_access.get_owned_subscription(subscription_name, customer)
	problem = get_problem(subscription)
	if problem:
		frappe.throw(problem, UpgradeNotAllowed)
	address = frappe.get_doc("Address", subscription.custom_service_address)
	now, options = get_dearer_options(subscription, address)
	if not options:
		frappe.throw(_("You are on our top plan."), UpgradeNotAllowed)
	ids = {quote_choices.make_option_id(package, frequency) for package, frequency, _price in options}
	name = find_open_quote(customer, address.name, ids) or make_quote(customer, address, now, options)
	return {"quotation": name, "url": quote_link.get_quote_path(name)}


def find_open_quote(customer: str, address: str, option_ids: set[str]) -> str | None:
	"""An open quote of the property that offers exactly these plans, so a second tap does not make a second quote."""
	names = frappe.get_all(
		"Quotation",
		filters={
			"quotation_to": "Customer",
			"party_name": customer,
			"shipping_address_name": address,
			"docstatus": 1,
			"status": ["in", ("Open", "Replied")],
			"custom_subscription": ["is", "not set"],
		},
		pluck="name",
		order_by="creation desc",
		limit=10,
	)
	for name in names:
		offered = set(
			quote_choices.get_groups(frappe.get_doc("Quotation", name)).get(quote_choices.PLAN_GROUP, [])
		)
		if offered == option_ids:
			return name
	return None


def make_quote(customer: str, address, now: float, options: list[tuple[str, str, float]]) -> str:
	"""Submitted, as a quote must be to open from its link, with the cheapest dearer plan recommended."""
	package, frequency, _price = options[0]
	with once_off_order.as_system_user():
		if property_quotation.get_party(address) != ("Customer", customer):
			frappe.throw(_("This property is not on your account."), frappe.PermissionError)
		name = property_quotation.make_quotation(address.name, package, frequency, [], dearer_than=now)
		quotation = frappe.get_doc("Quotation", name)
		quotation.flags.is_upgrade_quote = True
		try:
			quotation.submit()
		except quote_approval.QuoteNeedsApproval:
			frappe.throw(
				_("We need to check this quote first. Please call or WhatsApp us."), UpgradeNotAllowed
			)
	return name


def get_running_plan(customer: str, address: str):
	"""The customer's running package plan at this property, or None. A quote of a property that has one changes it."""
	for name in frappe.get_all(
		"Subscription",
		filters={
			"party_type": "Customer",
			"party": customer,
			"custom_service_address": address,
			"status": ["in", properties.RUNNING_STATUSES],
		},
		pluck="name",
		order_by="start_date asc",
	):
		subscription = frappe.get_doc("Subscription", name)
		if plan_change.get_package_row(subscription):
			return subscription
	return None


def accept(subscription, quotation, rows) -> dict:
	"""The accepted quote's plan replaces the running one from the next period start. No deposit, no second plan."""
	# The upgrade quote can still be open when the customer pauses
	if plan_pause.has_pause_ahead(subscription):
		frappe.throw(_("This plan is paused."), UpgradeNotAllowed)
	row = next(row for row in rows if offer_subscription.is_package(row.item_code))
	package = package_options.get_definition(row.item_code)
	frequency = package_options.get_frequency(row.item_code)
	line = offer_subscription.get_row_line(row) if frequency else None
	if not frequency:
		# A quote made before one line per package: its row is the package itself, and it is priced again
		option = quote_choices.get_option(row)
		frequency = option.split(quote_choices.SEPARATOR)[2] if option else get_frequency(row)
	preview = plan_change.change(subscription.name, subscription.party, package, frequency, line)
	frappe.db.set_value("Quotation", quotation.name, "custom_subscription", subscription.name)
	return {"next": "upgrade", "startDate": preview["effectiveOn"], "isInvited": False}


def get_frequency(row) -> str:
	return next(name for name, visits in VISITS_PER_MONTH.items() if visits == cint(row.qty))
