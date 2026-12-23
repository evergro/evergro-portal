"""Moves running plans of several rows to one line at the same price (spec 070 Phase 5). Run by hand, never by a deploy:

    bench --site <site> execute portal.services.package_migration.run
    bench --site <site> execute portal.services.package_migration.run --kwargs "{'is_dry_run': 0}"

    bench --site <site> execute portal.services.package_migration.choose_standard --kwargs "{'is_dry_run': 0}"

A plan from before the packages (Phase 7) moves only when **Move to package** on its Subscription names the Item it
becomes. The first prints what would happen and writes nothing. The second writes only when no plan's figures move by a cent.
Running it again finds nothing to do."""

import frappe
from frappe import _
from frappe.utils import cint, flt

from portal.services import (
	birthday_month,
	offer_catalogue,
	offer_pricing,
	offer_subscription,
	package_options,
	package_price,
	plan_change,
	plan_figures,
	rate_card,
	service_names,
)
from portal.services.area_pricing import SETTINGS, VISITS_PER_MONTH
from portal.services.first_invoice_discount import FIELD as FIRST_INVOICE_PERCENT
from portal.services.visit_budget import VISITS_FIELD

WAIT, MOVE, DIFFERS = "Wait", "Move", "Differs"
FOLDED_ITEMS = (*offer_subscription.SLICE_ITEMS, *offer_catalogue.GREENCARE, offer_catalogue.CALL_OUT_ITEM)


MAPPING = "custom_move_to_package"


class PlanWaits(frappe.ValidationError):
	"""This plan is left as it is, with the reason."""


def run(is_dry_run: int = 1) -> list[dict]:
	"""Returns a row for each plan looked at, and prints them. Anything that differs stops every plan."""
	rows = [try_plan(subscription) for subscription in get_plans_to_move()]
	is_blocked = any(row["result"] == DIFFERS for row in rows)
	is_written = not cint(is_dry_run) and not is_blocked
	if is_written:
		for row in rows:
			if row["result"] == MOVE:
				move(frappe.get_doc("Subscription", row["subscription"]))
	print_rows(rows, is_written, is_blocked)
	return rows


def choose_standard(is_dry_run: int = 1) -> dict:
	"""Fills **Move to package** where it is empty (owner, 2026-12-23): Standard for everyone, the yard for a home and the
	property for a business, at the visits a month the plan has now. What staff chose stays. Run by hand, as `run`."""
	chosen = {}
	for subscription in get_plans_to_move():
		if is_legacy(subscription) and not subscription.get(MAPPING):
			chosen[subscription.name] = get_standard_item(subscription)
	for name, item in chosen.items():
		print(" | ".join([name, item or _("No Standard Item for its visits a month")]))
		if item and not cint(is_dry_run):
			frappe.db.set_value("Subscription", name, MAPPING, item)
	return chosen


def get_standard_item(subscription) -> str | None:
	visits = plan_figures.get_visits_a_month(subscription)
	is_business = any(is_business_item(get_item(row)) for row in subscription.plans)
	return next(
		(
			option.item
			for option in package_options.get_options()
			if option.package == offer_pricing.STANDARD
			and VISITS_PER_MONTH[option.frequency] == visits
			and bool(option.is_hand_priced) == is_business
		),
		None,
	)


def is_business_item(item: str) -> bool:
	return item == service_names.LEGACY_ESTATE or item.startswith(service_names.LEGACY_PROPERTY_PREFIX)


def get_plans_to_move() -> list:
	return [plan for plan in rate_card.get_running_plans() if is_old_shape(plan)]


def is_old_shape(subscription) -> bool:
	has_old_rows = plan_change.get_package_row(subscription) or is_legacy(subscription)
	return bool(has_old_rows) and not rate_card.get_sold_item(subscription)


def is_legacy(subscription) -> bool:
	"""A plan staff made before the packages."""
	return any(is_legacy_item(get_item(row)) for row in subscription.plans)


def is_legacy_item(item: str) -> bool:
	return item in service_names.LEGACY_LAWN or is_business_item(item)


def try_plan(subscription) -> dict:
	"""Moves the plan, compares it with itself before, and takes the move back."""
	row = {"subscription": subscription.name, "customer": subscription.party, "result": MOVE, "note": ""}
	# Read first: the move changes the document
	is_same_work = not is_legacy(subscription)
	frappe.db.savepoint("package_migration")
	try:
		old = plan_figures.get_figures(subscription.name)
		price = move(subscription)
		new = plan_figures.get_figures(subscription.name)
		row.update(get_outcome(subscription, old, new, is_same_work), **price, old=old, new=new)
	except PlanWaits as reason:
		row.update(result=WAIT, note=str(reason))
	except frappe.ValidationError as problem:
		# A missing price or a billed day: nobody guesses, staff look at it
		row.update(result=WAIT, note=str(problem))
	finally:
		frappe.db.rollback(save_point="package_migration")
		frappe.clear_messages()
	return row


def get_outcome(subscription, old: dict, new: dict, is_same_work: bool = True) -> dict:
	differences = plan_figures.get_differences(old, new, is_same_work)
	if not differences:
		return {"result": MOVE}
	changes = "; ".join(f"{name}: {old[name]} > {new[name]}" for name in differences)
	if not is_same_work and "visits" in differences:
		return {
			"result": WAIT,
			"note": _("Choose a package with the same visits a month. {0}").format(changes),
		}
	months = offer_subscription.get_months_per_invoice(subscription.name)
	is_birthday = birthday_month.is_birthday_invoice(
		subscription, frappe.utils.getdate(subscription.current_invoice_start), months
	)
	if is_birthday and not set(differences) - {"total", "grand_total", "rounded_total"}:
		# Half of a rate in cents rounds on every row, and once on one line, so this one invoice cannot be equal
		return {"result": WAIT, "note": _("The next invoice is the birthday month's. {0}").format(changes)}
	return {"result": DIFFERS, "note": changes}


def move(subscription) -> dict:
	"""Writes the one price and the one row. Returns the price for the table."""
	assert_can_move(subscription)
	old_item, item = get_items(subscription)
	price = get_price(subscription, item)
	write_price(subscription, item, price)
	write_rows(subscription, item)
	move_visits(subscription.name, old_item, item)
	return {"item": item, "price": price["rate"], "reason": price["reason"]}


def assert_can_move(subscription) -> None:
	if subscription.get("custom_pending_change"):
		raise PlanWaits(_("A plan change is waiting to start."))
	if not subscription.get("custom_service_address"):
		raise PlanWaits(_("The plan has no Service Address."))
	if any(flt(row.get(FIRST_INVOICE_PERCENT)) for row in subscription.plans):
		raise PlanWaits(_("The first invoice's discount is not used yet."))
	if is_legacy(subscription):
		assert_mapped(subscription)
		return
	packages = [row for row in subscription.plans if offer_subscription.is_package(get_item(row))]
	unknown = [get_item(row) for row in subscription.plans if not is_folded(row) and not is_kept(row)]
	if len(packages) != 1 or unknown:
		raise PlanWaits(
			_("Rows this tool does not know: {0}").format(", ".join(unknown) or _("two packages"))
		)


def assert_mapped(subscription) -> None:
	"""Which package an older plan becomes is the owner's choice, never a guess."""
	item = subscription.get(MAPPING)
	if not item:
		raise PlanWaits(_("Choose Move to package on the Subscription."))
	if not package_options.is_sold_item(item):
		raise PlanWaits(_("{0} is not an Item we sell a plan as.").format(item))
	if any(offer_subscription.is_package(get_item(row)) for row in subscription.plans):
		raise PlanWaits(_("The plan has an older maintenance row and a package."))


def get_item(row) -> str:
	return plan_change.get_row_item(row)


def is_folded(row) -> bool:
	"""Whether the row becomes part of the one line."""
	item = get_item(row)
	return item in FOLDED_ITEMS or offer_subscription.is_package(item) or is_legacy_item(item)


def is_kept(row) -> bool:
	return offer_subscription.is_add_on(get_item(row))


def get_items(subscription) -> tuple[str, str]:
	"""(the Item the visits name now, the Item sold)."""
	if is_legacy(subscription):
		old = next(get_item(row) for row in subscription.plans if is_legacy_item(get_item(row)))
		return old, subscription.get(MAPPING)
	row = plan_change.get_package_row(subscription)
	visits = cint(frappe.get_cached_value("Subscription Plan", row.plan, VISITS_FIELD))
	frequency = next((name for name, count in VISITS_PER_MONTH.items() if count == visits), None)
	item = package_options.get_sold_item(get_item(row), frequency)
	if not item:
		raise PlanWaits(_("No Item is sold for {0} at {1} visits a month.").format(get_item(row), visits))
	return get_item(row), item


def get_price(subscription, item: str) -> dict:
	"""What the folded rows bill a month today, split into the parts the discounts and visit hours read."""
	lines = [
		line
		for row, line in zip(subscription.plans, plan_figures.get_month_lines(subscription), strict=True)
		if is_folded(row)
	]
	group = frappe.db.get_single_value(SETTINGS, "referral_item_group")
	greencare = [line for line in lines if line["item"] in offer_catalogue.GREENCARE]
	rate = flt(sum(line["amount"] for line in lines), 2)
	if rate <= 0:
		raise PlanWaits(_("The plan bills nothing today."))
	return {
		"rate": rate,
		"visit_amount": flt(rate - sum(line["amount"] for line in greencare), 2),
		"referral_base": flt(
			sum(
				line["amount"]
				for line in lines
				if frappe.db.get_value("Item", line["item"], "item_group") == group
			),
			2,
		),
		"extra_item": greencare[0]["item"] if greencare else None,
		"reason": get_legacy_reason()
		if is_legacy(subscription)
		else get_reason(rate, rate_card.get_rate(subscription.custom_service_address, item)),
	}


def get_legacy_reason() -> str:
	"""Always by hand, so no price increase works an older price out again by itself."""
	return _("Price at migration of a plan from before the packages")


def get_reason(rate: float, card: float | None) -> str:
	"""Empty when the price is today's rate card to the cent: only then may a price increase work it out again."""
	if card is None:
		return _("Price at migration, the rate card has no price for this property")
	difference = flt(rate - card, 2)
	if not difference:
		return ""
	return _("Price at migration, differs from the rate card by R{0}").format(f"{difference:,.2f}")


def write_price(subscription, item: str, price: dict) -> None:
	package_price.set_price(
		item,
		subscription.party,
		subscription.custom_service_address,
		price["rate"],
		visit_amount=price["visit_amount"],
		referral_base=price["referral_base"],
		extra_item=price["extra_item"],
		valid_from=package_price.get_price_start(subscription.current_invoice_start),
		reason=price["reason"],
		basis=_("What the plan's rows billed before one line"),
	)


def write_rows(subscription, item: str) -> None:
	frequency = package_options.get_frequency(item)
	interval = offer_subscription.get_plan_interval(subscription.plans[0].plan)
	plan = offer_subscription.get_plan(item, VISITS_PER_MONTH[frequency], interval)
	if not plan:
		raise PlanWaits(_("No Subscription Plan bills {0}.").format(item))
	kept = [{"plan": row.plan, "qty": row.qty} for row in subscription.plans if not is_folded(row)]
	subscription.set("plans", [])
	for row in [{"plan": plan, "qty": 1}, *kept]:
		subscription.append("plans", row)
	subscription.set(MAPPING, None)
	# Nothing changes for the customer, so nobody is told their plan changed
	subscription.flags.is_plan_change_told = True
	subscription.save(ignore_permissions=True)


def move_visits(subscription: str, old_item: str, item: str) -> None:
	"""Visits still to come are for the Item sold. Finished ones are history."""
	visits = {"subscription": subscription, "status": "Upcoming", "service": old_item}
	for name in frappe.get_all("Service Visit", filters=visits, pluck="name", order_by="name asc"):
		frappe.db.set_value("Service Visit", name, "service", item, update_modified=False)


def print_rows(rows: list[dict], is_written: bool, is_blocked: bool) -> None:
	for row in rows:
		figures = (
			f"R{row['old']['grand_total']:,.2f} > R{row['new']['grand_total']:,.2f}" if "new" in row else ""
		)
		parts = [row["result"], row["subscription"], row["customer"], row.get("item", ""), figures]
		print(" | ".join([*parts, row.get("reason", ""), row["note"]]))
	counts = {result: sum(row["result"] == result for row in rows) for result in (MOVE, WAIT, DIFFERS)}
	print(counts)
	if is_blocked:
		print("Nothing was written: a plan's figures would change.")
	else:
		print("Written." if is_written else "Dry run: nothing was written.")
