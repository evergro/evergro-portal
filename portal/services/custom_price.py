"""A price set by hand (spec 070 Decision 12): flagged Custom with a reason and a review date, never worked out again by
itself, and below the floor only for a Sales Manager."""

import frappe
from frappe import _
from frappe.utils import flt, nowdate

from portal.services import area_rates, package_options, package_price, plan_access, plan_change, pricing
from portal.services.area_pricing import VISITS_PER_MONTH
from portal.services.offer_pricing import PREMIUM

MANAGER = "Sales Manager"


def get_agreed_message() -> str:
	return _("Your price was agreed with us. Please call or WhatsApp us.")


def get_floor(frequency: str) -> float:
	"""A month's visits at the minimum charge for one visit."""
	return flt(area_rates.get_minimum_visit(frequency) * VISITS_PER_MONTH[frequency], 2)


def get_parts(package: str, frequency: str, price: float, greencare: str | None, reason: str) -> dict:
	"""The parts of a price typed by staff. GreenCare inside it is taken at its list price."""
	if not (reason or "").strip():
		frappe.throw(_("Say why this price is set by hand."))
	if package == PREMIUM and not greencare:
		frappe.throw(_("Choose the GreenCare size for the Premium price."))
	extra = greencare if package == PREMIUM else None
	visit_amount = flt(flt(price) - (get_greencare_price(extra) if extra else 0), 2)
	if visit_amount <= 0:
		frappe.throw(
			_("The price of {0} is too low.").format(frappe.get_cached_value("Item", package, "item_name"))
		)
	return {
		"rate": flt(price, 2),
		"visit_amount": visit_amount,
		"referral_base": visit_amount,
		"extra_item": extra,
		"reason": reason.strip(),
	}


def get_greencare_price(item: str) -> float:
	price = pricing.get_selling_price(item)
	if not price:
		frappe.throw(_("{0} has no list price.").format(item))
	return flt(price)


def get_basis(reason: str) -> str:
	name = frappe.utils.get_fullname(frappe.session.user)
	return _("Set by hand: {0}, {1}, {2}").format(reason.strip(), name, nowdate())


def assert_floor(frequency: str, visit_amount: float) -> None:
	floor = get_floor(frequency)
	if flt(visit_amount) < floor and MANAGER not in frappe.get_roles():
		frappe.throw(
			_("R{0} of visits is below the minimum of R{1} a month, so a Sales Manager must do this.").format(
				f"{visit_amount:,.2f}", f"{floor:,.2f}"
			),
			frappe.PermissionError,
		)


def is_custom(customer: str, address: str | None) -> bool:
	"""Whether the newest package price of this property was set by hand."""
	rows = frappe.get_all(
		"Item Price",
		filters={
			"item_code": ["in", package_options.get_sold_items() or [""]],
			"price_list": pricing.PRICE_LIST,
			"customer": customer,
		},
		fields=["custom_property", "custom_price_source"],
		order_by="valid_from desc, creation desc",
	)
	latest = next((row for row in rows if (row.custom_property or "") == (address or "")), None)
	return bool(latest) and latest.custom_price_source == package_price.CUSTOM


def get_package_item(subscription) -> str:
	row = plan_change.get_package_row(subscription)
	item = plan_change.get_row_item(row) if row else None
	if not item or not package_options.is_sold_item(item):
		frappe.throw(_("This plan has no one-line package, so its price cannot be changed here."))
	if subscription.get("custom_pending_change"):
		frappe.throw(_("A change is waiting on this plan. Change the price after it starts."))
	return item


def set_by_hand(subscription, price: float, greencare: str | None, reason: str) -> str:
	"""From the next period start. Returns that day."""
	item = get_package_item(subscription)
	package, frequency = package_options.get_definition(item), package_options.get_frequency(item)
	parts = get_parts(package, frequency, price, greencare, reason)
	assert_floor(frequency, parts["visit_amount"])
	day = plan_access.get_next_period_start(subscription)
	package_price.set_price(
		item,
		subscription.party,
		subscription.custom_service_address,
		parts["rate"],
		visit_amount=parts["visit_amount"],
		referral_base=parts["referral_base"],
		extra_item=parts["extra_item"],
		valid_from=day,
		reason=parts["reason"],
		basis=get_basis(reason),
	)
	subscription.add_comment("Comment", _("Price set to R{0} from {1}: {2}").format(price, day, reason))
	return str(day)


def return_to_rate_card(subscription) -> str:
	"""Today's rate card from the next period start. Returns that day."""
	item = get_package_item(subscription)
	if package_options.is_hand_priced(item):
		frappe.throw(_("A business package has no rate card. Set its price by hand."))
	package, frequency = package_options.get_definition(item), package_options.get_frequency(item)
	line = plan_change.get_new_line(subscription, package, frequency)
	day = plan_access.get_next_period_start(subscription)
	package_price.set_from_line(line, subscription.party, subscription.custom_service_address, day)
	subscription.add_comment("Comment", _("Back on the rate card from {0}").format(day))
	return str(day)
