"""Telling customers about a price increase (spec 070 Phase 6). Staff read the words first and press the button; nothing
goes out by itself. A customer hears it in the portal, and by email and WhatsApp when those are switched on and the
customer takes them."""

import math

import frappe
from frappe import _
from frappe.utils import add_days, add_months, date_diff, flt, getdate, now_datetime

from portal.services import (
	area_rates,
	customer_notifications,
	first_invoice_discount,
	offer_subscription,
	package_price,
	plan_access,
	price_increase,
	rate_card,
	subscription_discount,
)

KIND = "Price Change"
ROW = "Price Increase Customer"
SUBJECT = "Bought at the old price"


def get_rows(doc) -> list:
	"""The customers who will pay another amount."""
	return [row for row in doc.customers if flt(row.new_month) != flt(row.old_month)]


def get_first_day(subscription, effective_date):
	"""The start of the first period that bills the new price."""
	day = getdate(subscription.current_invoice_start)
	months = offer_subscription.get_months_per_invoice(subscription.name)
	if months < 1:
		# Paid per visit: a period is one or two weeks
		days = 7 * offer_subscription.WEEKS_IN_MONTH * months
		return add_days(day, days * max(0, math.ceil(date_diff(effective_date, day) / days)))
	count = 0
	while add_months(day, count) < getdate(effective_date):
		count += months
	return getdate(add_months(day, count))


def has_discount(subscription) -> bool:
	fields = (
		"additional_discount_percentage",
		"additional_discount_amount",
		subscription_discount.PERCENT,
		subscription_discount.AMOUNT,
	)
	is_yearly = offer_subscription.get_months_per_invoice(subscription.name) > 1
	return any(flt(subscription.get(field)) for field in fields) or bool(
		is_yearly and first_invoice_discount.get_annual_percent()
	)


def get_text(row, doc) -> str:
	subscription = frappe.get_doc("Subscription", row.subscription)
	text = _("Your plan at {0} goes from {1} to {2} a month from your invoice of {3}.").format(
		plan_access.get_property_text(subscription),
		plan_access.get_money_text(row.old_month),
		plan_access.get_money_text(row.new_month),
		frappe.utils.formatdate(get_first_day(subscription, doc.effective_date), "d MMMM yyyy"),
	)
	if has_discount(subscription):
		text += " " + _("Your discount still comes off these amounts.")
	return text


def get_channels() -> dict:
	"""Whether the owner has switched on the email and the WhatsApp of this message."""
	whatsapp = "WhatsApp Notification"
	return {
		"email": bool(frappe.db.get_value("Notification", KIND, "enabled")),
		"whatsapp": bool(
			frappe.db.exists("DocType", whatsapp)
			and frappe.db.exists(whatsapp, {"name": KIND, "disabled": 0})
		),
	}


def get_preview(doc) -> dict:
	rows = get_rows(doc)
	without = [
		row.customer_name for row in rows if not customer_notifications.get_customer_users(row.customer)
	]
	return {
		"text": get_text(rows[0], doc) if rows else "",
		"count": len(rows),
		"without_login": without,
		"channels": get_channels(),
	}


def send(doc) -> dict:
	"""Once for each customer and property: pressing it again tells only the ones not told yet."""
	if doc.docstatus != 1:
		frappe.throw(_("Submit the increase first."))
	if getdate() >= getdate(doc.effective_date):
		frappe.throw(_("The new prices have started, so it is too late for this notice."))
	told, not_told = [], []
	for row in get_rows(doc):
		if row.is_told:
			continue
		subscription = frappe.get_doc("Subscription", row.subscription)
		logs = customer_notifications.notify(
			row.customer,
			KIND,
			_("Your new price"),
			get_text(row, doc),
			plan_access.get_plan_link(subscription),
			(ROW, row.name),
		)
		(told if logs else not_told).append(row.customer_name)
		if logs:
			row.db_set("is_told", 1)
	if told and not doc.notice_sent_on:
		doc.db_set("notice_sent_on", now_datetime())
	return {"told": told, "not_told": not_told, "channels": get_channels()}


def list_late_buyers() -> None:
	"""Daily job: whoever took a plan, or changed one, after an increase was submitted pays the old card after the day.
	One ToDo for each increase names them, so staff can decide."""
	names = frappe.get_all(
		"Price Increase",
		filters={"docstatus": 1, "effective_date": [">=", getdate()]},
		pluck="name",
		order_by="effective_date asc",
	)
	for name in names:
		doc = frappe.get_doc("Price Increase", name)
		buyers = get_late_buyers(doc) if price_increase.is_for_everyone(doc) else []
		if buyers:
			write_todo(doc, buyers)


def get_late_buyers(doc) -> list[str]:
	"""Rate card plans whose price on the day is not the one of the card of that day, and which staff have not decided on
	in the increase."""
	card = area_rates.get_card(doc.effective_date)
	raised = {(row.subscription, row.item): row for row in doc.customers if row.item_price}
	left = {(row.subscription, row.item) for row in [*doc.customers, *doc.not_changed] if not row.item_price}
	buyers = []
	for plan in rate_card.get_running_plans():
		item = rate_card.get_sold_item(plan)
		price = price_increase.find_price(plan, item, doc.effective_date) if item else None
		if not price or price.custom_price_source != package_price.RATE_CARD or (plan.name, item) in left:
			continue
		row = raised.get((plan.name, item))
		if row and flt(row.new_price, 2) == flt(price.price_list_rate, 2):
			continue
		rate = rate_card.get_rate(plan.get("custom_service_address"), item, card)
		if rate is not None and flt(rate, 2) != flt(price.price_list_rate, 2):
			buyers.append(plan.name)
	return buyers


def write_todo(doc, subscriptions: list[str]) -> None:
	description = _(
		"{0}: these plans were bought or changed after {1} was submitted and keep the old price after {2}: {3}. Open each Subscription and use Price > Return to rate card on or after that day."
	).format(SUBJECT, doc.name, frappe.utils.formatdate(doc.effective_date), ", ".join(subscriptions))
	reference = {"reference_type": doc.doctype, "reference_name": doc.name, "status": "Open"}
	existing = frappe.db.get_value("ToDo", reference)
	if existing:
		frappe.db.set_value("ToDo", existing, "description", description)
		return
	owner = doc.owner if frappe.db.get_value("User", doc.owner, "enabled") else "Administrator"
	values = {**reference, "doctype": "ToDo", "allocated_to": owner, "description": description}
	frappe.get_doc(values).insert(ignore_permissions=True)
