"""Subscription Plans priced from the price list, and the Subscription a quote or a customer starts (spec 028).

Plans never hold money: each is Based On Price List, so a new Item Price changes every next invoice."""

import frappe
from erpnext.selling.doctype.quotation.quotation import _make_customer
from frappe import _
from frappe.utils import add_days, cint, getdate

from portal.services import (
	offer_catalogue,
	package_options,
	package_price,
	pricing,
	properties,
	quote_choices,
	route_zones,
	visit_schedule,
)
from portal.services.area_pricing import FREQUENCIES, SETTINGS, VISITS_PER_MONTH
from portal.services.offer_pricing import ADD_ON_GROUP, PACKAGE_GROUP, get_package_plan_name
from portal.services.visit_budget import VISITS_FIELD

SLICE_ITEMS = [*offer_catalogue.LAWN, "SVC-PAVE", "SVC-BEDS"]
START_DAYS = 4
MONTH, YEAR, WEEK = "Month", "Year", "Week"
# A month pays 4 weeks of visits (spec 019 Decision 13)
WEEKS_IN_MONTH = 4
MONTHS_IN_YEAR = 12


def get_plan_specs() -> list[tuple[str, int, str]]:
	"""(item, visits a month, plan name) for every plan the offer needs (Decision 9)."""
	specs = []
	for frequency in FREQUENCIES:
		visits, label = VISITS_PER_MONTH[frequency], _(frequency).lower()
		for item in [*SLICE_ITEMS, offer_catalogue.CALL_OUT_ITEM]:
			specs.append((item, visits, f"{get_item_name(item)}, {label}"))
		definitions = {
			"item_group": PACKAGE_GROUP,
			"name": ["not in", package_options.get_sold_items() or [""]],
		}
		for item in frappe.get_all("Item", filters=definitions, pluck="name"):
			specs.append((item, visits, get_package_plan_name(item, frequency)))
	for option in package_options.get_options():
		# The one plan of an Item sold, named as the Item (spec 070 Decision 5)
		specs.append((option.item, VISITS_PER_MONTH[option.frequency], get_item_name(option.item)))
	specs += [(item, 1, f"{get_item_name(item)}, {_('monthly')}") for item in offer_catalogue.GREENCARE]
	offered = {"item_group": ADD_ON_GROUP, "disabled": 0, "name": ["not in", offer_catalogue.RETIRED_ADD_ONS]}
	for item in frappe.get_all("Item", filters=offered, pluck="name"):
		if pricing.is_monthly(item) and not frappe.db.exists(
			"Subscription Plan", {"item": item, "billing_interval": MONTH}
		):
			specs.append((item, 1, get_item_name(item)))
	return specs


def get_item_name(item: str) -> str:
	return frappe.db.get_value("Item", item, "item_name") or item


def seed_plans() -> None:
	"""Safe to run twice: a plan of that name, or for an add-on any plan of the item, is never touched."""
	for item, visits, name in get_plan_specs():
		if not frappe.db.exists("Item", item) or frappe.db.exists("Subscription Plan", name):
			continue
		# A package or GreenCare plan made under its old name is the same plan: a second one would split the choice
		if (is_package(item) or item in offer_catalogue.GREENCARE) and frappe.db.exists(
			"Subscription Plan", {"item": item, VISITS_FIELD: visits, "billing_interval": MONTH}
		):
			continue
		frappe.get_doc(
			{
				"doctype": "Subscription Plan",
				"plan_name": name,
				"item": item,
				"price_determination": "Based On Price List",
				"price_list": pricing.PRICE_LIST,
				"currency": "ZAR",
				"billing_interval": "Month",
				"billing_interval_count": 1,
				VISITS_FIELD: visits,
			}
		).insert(ignore_permissions=True)


def seed_yearly_plans() -> None:
	"""A yearly twin of every monthly plan of the offer's items, the same in all but the interval (spec 043 Decision
	4). Safe to run twice: a plan of that name is never touched."""
	items = {item for item, _visits, _name in get_plan_specs()}
	items |= set(frappe.get_all("Item", filters={"item_group": ADD_ON_GROUP}, pluck="name"))
	monthly = frappe.get_all(
		"Subscription Plan",
		filters={"item": ["in", list(items) or [""]], "billing_interval": MONTH, "billing_interval_count": 1},
		pluck="name",
	)
	for name in monthly:
		plan = frappe.get_doc("Subscription Plan", name)
		yearly_name = _("{0}, paid yearly").format(plan.plan_name)
		if frappe.db.exists("Subscription Plan", yearly_name):
			continue
		twin = frappe.copy_doc(plan)
		twin.update({"plan_name": yearly_name, "billing_interval": YEAR, "billing_interval_count": 1})
		twin.insert(ignore_permissions=True)


def seed_visit_plans() -> None:
	"""A business that pays for each visit, not by the month (spec 076): the business packages billed every week or every
	two weeks. Safe to run twice: a plan of that name is never touched."""
	for option in package_options.get_options():
		name = _("{0}, paid per visit").format(get_item_name(option.item))
		if not option.is_hand_priced or frappe.db.exists("Subscription Plan", name):
			continue
		visits = VISITS_PER_MONTH[option.frequency]
		frappe.get_doc(
			{
				"doctype": "Subscription Plan",
				"plan_name": name,
				"item": option.item,
				"price_determination": "Based On Price List",
				"price_list": pricing.PRICE_LIST,
				"currency": "ZAR",
				"billing_interval": WEEK,
				"billing_interval_count": WEEKS_IN_MONTH // visits,
				VISITS_FIELD: visits,
			}
		).insert(ignore_permissions=True)


def get_invoices_a_month(plan: str) -> int:
	"""Four for a plan billed every week, two for one billed every two weeks, else one. A sold Item's price is a month's,
	so each of these invoices bills this share of it."""
	interval, count = frappe.get_cached_value(
		"Subscription Plan", plan, ["billing_interval", "billing_interval_count"]
	)
	return max(WEEKS_IN_MONTH // (count or 1), 1) if interval == WEEK else 1


def get_plan_months(plan: str) -> int:
	"""How many months one invoice of the plan covers: twelve for a yearly plan, else one."""
	interval, count = frappe.get_cached_value(
		"Subscription Plan", plan, ["billing_interval", "billing_interval_count"]
	)
	return MONTHS_IN_YEAR * (count or 1) if interval == YEAR else 1


def get_months_per_invoice(subscription: str) -> float:
	"""ERPNext refuses plans of mixed intervals on one subscription, so its first row tells. A plan paid per visit bills a
	quarter or half a month."""
	plan = frappe.db.get_value(
		"Subscription Plan Detail", {"parent": subscription, "parenttype": "Subscription"}, "plan"
	)
	if not plan:
		return 1
	invoices = get_invoices_a_month(plan)
	return get_plan_months(plan) if invoices == 1 else 1 / invoices


def get_plan_interval(plan: str) -> str:
	return frappe.get_cached_value("Subscription Plan", plan, "billing_interval") or MONTH


def get_plan(item: str, visits: int, interval: str = MONTH) -> str | None:
	"""The plan for the item at the package's visits, else a monthly one (GreenCare, add-ons), else any of the item.
	Only plans billed at the interval: a yearly subscription takes yearly plans (spec 043)."""
	for filters in ({VISITS_FIELD: visits}, {VISITS_FIELD: 1}, {}):
		plans = frappe.get_all(
			"Subscription Plan",
			filters={"item": item, "billing_interval": interval, **filters},
			fields=["name", "price_determination"],
			order_by="creation asc",
		)
		# A plan priced from the list first, so an old fixed price does not win over the price list
		plans.sort(key=lambda plan: plan.price_determination != "Based On Price List")
		if plans:
			return plans[0].name
	return None


def is_once_off_add_on(item: str, plan: str | None) -> bool:
	"""The one rule for what a plan quote bills once: an add-on with no plan that is not billed by the month."""
	return not plan and not pricing.is_monthly(item) and is_add_on(item)


def get_plan_rows(lines: list[dict], interval: str = MONTH) -> tuple[list[dict], list[str]]:
	"""One plan row for each line, with the line's quantity. A once-off line has no plan and is returned apart."""
	package = next((line for line in lines if is_package(line["item_code"])), None)
	if not package:
		frappe.throw(_("The quote has no package line, so it is not a plan."))
	visits = get_line_visits(package["item_code"], package["qty"])
	rows, once_off = [], []
	for line in lines:
		plan = get_plan(line["item_code"], visits, interval)
		if is_once_off_add_on(line["item_code"], plan):
			once_off.append(line["item_code"])
		elif not plan:
			frappe.throw(_("No Subscription Plan bills item {0}.").format(line["item_code"]))
		else:
			rows.append({"plan": plan, "qty": get_whole_quantity(line)})
	return rows, once_off


def get_line_visits(item: str, qty) -> int:
	"""The visits a month a package line stands for: the frequency of the Item sold. An older quote's package row says
	it with its quantity."""
	frequency = package_options.get_frequency(item)
	return VISITS_PER_MONTH[frequency] if frequency else cint(qty)


def get_row_line(row) -> dict:
	"""A quote row as the line a plan is made from, with the price it quoted."""
	return {
		"item_code": row.item_code,
		"qty": row.qty,
		"rate": row.rate,
		"custom_price_parts": row.get("custom_price_parts"),
		"custom_price_basis": row.get("custom_price_basis"),
	}


def get_whole_quantity(line: dict) -> int:
	if cint(line["qty"]) != line["qty"]:
		frappe.throw(
			_("Item {0} has quantity {1}; a plan takes whole numbers.").format(line["item_code"], line["qty"])
		)
	return cint(line["qty"])


def is_package(item: str) -> bool:
	return frappe.db.get_value("Item", item, "item_group") == PACKAGE_GROUP


def is_add_on(item: str) -> bool:
	return frappe.db.get_value("Item", item, "item_group") == ADD_ON_GROUP


def get_start_dates(address: str, count: int = START_DAYS) -> list:
	zone = frappe.db.get_value("Address", address, "custom_route_zone")
	if not zone:
		frappe.throw(_("Address {0} has no route zone, so it has no visit day.").format(address))
	return get_zone_start_dates(zone, count)


def get_zone_start_dates(zone: str, count: int = START_DAYS) -> list:
	"""The zone's next open days, the first at least `first_visit_lead_days` from today (Decision 10)."""
	lead_days = cint(frappe.db.get_single_value(SETTINGS, "first_visit_lead_days"))
	day = add_days(getdate(), lead_days - 1)
	dates = []
	for _index in range(count):
		day = route_zones.get_next_open_day(zone, after=day)
		dates.append(day)
	return dates


def make_subscription(
	customer: str,
	address: str,
	lines: list[dict],
	start_date,
	ignore_permissions: bool = False,
	interval: str = MONTH,
) -> dict:
	"""The plan of the property, invoiced at the start of each month (or year, spec 043), its visits made from the zone
	(spec 021)."""
	if properties.get_plans(address, customer):
		frappe.throw(_("{0} already has a running plan.").format(address))
	rows, once_off = get_plan_rows(lines, interval)
	for line in lines:
		package_price.set_from_line(line, customer, address, package_price.get_price_start(start_date))
	subscription = frappe.get_doc(
		{
			"doctype": "Subscription",
			"party_type": "Customer",
			"party": customer,
			"company": frappe.defaults.get_global_default("company"),
			"start_date": getdate(start_date),
			"generate_invoice_at": "Beginning of the current subscription period",
			"plans": rows,
			"custom_service_address": address,
			"custom_create_service_visits": 1,
		}
	)
	subscription.insert(ignore_permissions=ignore_permissions)
	make_first_visits(subscription.name)
	return {"subscription": subscription.name, "onceOff": once_off}


def make_first_visits(subscription: str, is_announced: bool = True, replacing: tuple = ()) -> list[str]:
	"""The visits show on the Schedule at once. A setup gap (no target rate, no crew) must not undo the plan: it is
	logged, and the daily job tries again, as it does for every subscription (spec 021). Returns the new visits."""
	frappe.db.savepoint("first_visits")
	try:
		return visit_schedule.create_visits_for_subscription(subscription, is_announced, replacing)
	except frappe.ValidationError:
		frappe.db.rollback(save_point="first_visits")
		frappe.log_error(title=f"First service visits not created for {subscription}")
		return []


def get_quote_customer(quotation) -> str:
	"""A quote to a Lead makes the Customer here, as accepting it does: ERPNext links the Address and Contact (spec 062)."""
	if quotation.quotation_to == "Customer":
		return quotation.party_name
	return _make_customer(quotation.name).name


def start_subscription(quotation: str, start_date) -> dict:
	"""Staff: the Subscription of a submitted quote with a package line. The quote stops being chased."""
	doc = frappe.get_doc("Quotation", quotation)
	doc.check_permission("read")
	if doc.docstatus != 1 or doc.quotation_to not in ("Customer", "Lead") or not doc.shipping_address_name:
		frappe.throw(_("Submit a customer's or lead's quotation with a property (Shipping Address) first."))
	if doc.get("custom_subscription"):
		frappe.throw(_("Subscription {0} was already made from this quote.").format(doc.custom_subscription))
	if getdate(start_date) < getdate():
		frappe.throw(_("The start date cannot be in the past."))
	# A quote with plan options starts on its recommended one
	rows = quote_choices.get_kept_rows(doc, quote_choices.get_recommended(doc))
	lines = [get_row_line(item) for item in rows]
	result = make_subscription(get_quote_customer(doc), doc.shipping_address_name, lines, start_date)
	frappe.db.set_value("Quotation", quotation, "custom_subscription", result["subscription"])
	return result
