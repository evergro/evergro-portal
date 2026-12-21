import re

import frappe
from frappe import _
from frappe.utils import cint

from portal.services import service_names
from portal.services.area_pricing import is_band_pricing
from portal.services.offer_catalogue import GREENCARE
from portal.services.offer_pricing import ADD_ON_GROUP, PACKAGE_GROUP
from portal.services.profile import get_image_url
from portal.services.serializers import get_date_fields, serialize_property, serialize_property_plan
from portal.services.visit_budget import VISITS_FIELD

# A plan the customer still has. Cancelled and Completed ones are history, not a plan on the property.
RUNNING_STATUSES = ("Trialling", "Active", "Past Due Date", "Unpaid")
SETTINGS = "Evergro Portal Settings"
# Address types (spec 041): Service is a garden we look after, Billing is only where invoices go. A Property Setter adds
# Service to the standard list.
SERVICE = "Service"
BILLING = "Billing"
ADDRESS_FIELDS = [
	"name",
	"address_type",
	"address_line1",
	"address_line2",
	"city",
	"image",
	"custom_access_notes",
	"custom_latitude",
	"custom_longitude",
	"custom_lawn_area",
	"custom_area_band",
	"custom_paving_area",
	"custom_beds_area",
	"custom_lawn_shapes",
	"custom_lawn_verified",
]


class AccessNotesTooLong(frappe.ValidationError):
	pass


def is_customer_address(address: str, customer: str) -> bool:
	"""An address belongs to a customer through the standard Dynamic Link row on the Address."""
	return bool(
		address
		and frappe.db.exists(
			"Dynamic Link",
			{"parenttype": "Address", "parent": address, "link_doctype": "Customer", "link_name": customer},
		)
	)


def assert_owns_property(address: str, customer: str) -> None:
	# Someone else's address looks the same as a missing one, so ids cannot be guessed.
	# A disabled address is not a property any more.
	if not is_customer_address(address, customer) or frappe.db.get_value("Address", address, "disabled"):
		frappe.throw(_("Not found"), frappe.DoesNotExistError)


def validate_service_address(subscription) -> None:
	"""A plan may only point at one of its own customer's addresses, or the portal would show it to someone else."""
	address = subscription.get("custom_service_address")
	if not address:
		return
	if subscription.party_type != "Customer" or not is_customer_address(address, subscription.party):
		frappe.throw(
			_("Service Address {0} is not an address of {1}. Link the address to the customer first.").format(
				address, subscription.party
			)
		)


def list_properties(customer: str) -> list[dict]:
	linked = frappe.get_all(
		"Dynamic Link",
		filters={"parenttype": "Address", "link_doctype": "Customer", "link_name": customer},
		pluck="parent",
	)
	addresses = frappe.get_all(
		"Address",
		filters={"name": ["in", linked], "disabled": 0},
		fields=ADDRESS_FIELDS,
		order_by="creation asc",
	)
	return [
		build_property(address, customer)
		for address in addresses
		if is_property(address, addresses, customer)
	]


def is_property(address, addresses: list, customer: str) -> bool:
	"""A Service address is a garden. So is any other kind but Billing, for addresses made before the Service type
	(Other, Shipping). A Billing address is where invoices go: a property only when the customer has nothing else, or
	when a running plan is on it, so no plan disappears from the portal."""
	if address.address_type != BILLING:
		return True
	has_garden = any(other.address_type != BILLING for other in addresses)
	return not has_garden or bool(get_plans(address.name, customer))


def get_property(address: str, customer: str) -> dict:
	"""One property's page, with its price when it has no plan (spec 028). The list leaves the price out."""
	# Imported here because property_plan builds on this module
	from portal.services import property_plan

	row = frappe.db.get_value("Address", address, ADDRESS_FIELDS, as_dict=True)
	return build_property(row, customer, offer=property_plan.get_offer(address, customer))


def build_property(address, customer: str, offer: dict | None = None) -> dict:
	return serialize_property(
		id=address.name,
		address=format_address(address),
		photo=get_image_url(address.image, "Address", address.name),
		last_visit=get_last_visit_date(address.name, customer),
		plans=get_plans(address.name, customer),
		access_notes=address.custom_access_notes,
		latitude=address.custom_latitude,
		longitude=address.custom_longitude,
		lawn_area=address.custom_lawn_area,
		area_band=address.custom_area_band,
		paving_area=address.custom_paving_area,
		beds_area=address.custom_beds_area,
		lawn_shapes=address.custom_lawn_shapes,
		is_lawn_verified=address.custom_lawn_verified,
		is_band_pricing=is_band_pricing(),
		offer=offer,
	)


def format_address(address) -> str:
	# The second line holds the suburb when staff fill it in. Without it the city says where the property is.
	return ", ".join(part for part in (address.address_line1, address.address_line2 or address.city) if part)


def get_property_text(address: str) -> str:
	row = frappe.db.get_value("Address", address, ADDRESS_FIELDS, as_dict=True)
	return format_address(row) if row else ""


def get_last_visit_date(address: str, customer: str) -> str | None:
	last = frappe.get_all(
		"Service Visit",
		filters={"address": address, "customer": customer, "status": "Completed"},
		order_by="scheduled_date desc",
		limit=1,
		pluck="scheduled_date",
	)
	return get_date_fields(last[0]).get("date") if last else None


def get_plans(address: str, customer: str) -> list[dict]:
	subscription = frappe.qb.DocType("Subscription")
	detail = frappe.qb.DocType("Subscription Plan Detail")
	rows = (
		frappe.qb.from_(subscription)
		.join(detail)
		.on((detail.parent == subscription.name) & (detail.parenttype == "Subscription"))
		.select(detail.name, detail.plan, subscription.name.as_("subscription"), subscription.status)
		.where(subscription.custom_service_address == address)
		.where((subscription.party_type == "Customer") & (subscription.party == customer))
		.where(subscription.status.isin(RUNNING_STATUSES))
		.orderby(subscription.start_date)
		.orderby(subscription.name)
		.orderby(detail.idx)
	).run(as_dict=True)
	states = {name: get_state(name) for name in dict.fromkeys(row.subscription for row in rows)}
	return [get_plan(row, states[row.subscription]) for row in get_shown_rows(rows)]


def get_state(subscription: str) -> dict:
	"""The plan's state, for the pause, change and cancel buttons and banners on the property (spec 061)."""
	from portal.services import plan_access

	return {
		"subscription": subscription,
		**plan_access.get_state(frappe.get_doc("Subscription", subscription)),
	}


def get_shown_rows(rows: list) -> list:
	"""Each service is one plan: a package subscription (spec 028) bills one line per slice, and the customer reads the
	package and each add-on. Slices without a package read as one service."""
	groups = {row.name: get_item_group(row.plan) for row in rows}
	with_package = {row.subscription for row in rows if groups[row.name] == PACKAGE_GROUP}
	shown, sliced = [], set()
	for row in rows:
		if row.subscription in with_package and groups[row.name] not in (PACKAGE_GROUP, ADD_ON_GROUP):
			continue
		if get_plan_item(row.plan) in service_names.SLICE_ITEMS:
			if row.subscription in sliced:
				continue
			sliced.add(row.subscription)
		shown.append(row)
	return shown


def get_plan_item(plan: str) -> str:
	return frappe.get_cached_value("Subscription Plan", plan, "item")


def get_item_group(plan: str) -> str | None:
	return frappe.db.get_value("Item", get_plan_item(plan), "item_group")


def get_plan(row, state: dict) -> dict:
	plan = frappe.get_cached_doc("Subscription Plan", row.plan)
	visits_per_month = cint(plan.get(VISITS_FIELD))
	return serialize_property_plan(
		# The plan row's name, because one property can run the same plan twice
		id=row.name,
		name=get_plan_label(row.plan),
		# Required on new plans. An old plan saved without it shows no frequency rather than a guess
		frequency=get_frequency_text(visits_per_month) if visits_per_month > 0 else None,
		status=row.status,
		**state,
	)


def get_plan_label(plan_name: str) -> str:
	"""A plan in the customer's words, without how often (shown beside it): "Standard yard maintenance", "Weekly Dog
	Poop Scoop". A plan staff made by hand for some other item keeps its own name."""
	plan = frappe.get_cached_doc("Subscription Plan", plan_name)
	item_name, group = service_names.get_item(plan.item)
	label = service_names.get_service_label(plan.item)
	if not label and group == ADD_ON_GROUP:
		label = service_names.get_item_label(plan.item)
	elif not label and plan.item in GREENCARE:
		# Whatever the plan was named when it was made, the customer reads what GreenCare is today (spec 060)
		label = item_name.split(", ")[0]
	if not label:
		return plan.plan_name
	return _("{0}, paid yearly").format(label) if plan.billing_interval == "Year" else label


def get_frequency_text(visits_per_month: int) -> str:
	known = {4: _("Weekly"), 2: _("Every 2 weeks"), 1: _("Monthly")}
	return known.get(visits_per_month) or _("{0} visits a month").format(visits_per_month)


def update_access_notes(address: str, notes: str | None, customer: str) -> dict:
	"""Saves the notes through the Address document, so Frappe cleans the text and keeps the change in its history."""
	notes = (notes or "").strip()
	limit = frappe.get_single(SETTINGS).max_access_notes_length
	if len(notes) > limit:
		frappe.throw(_("Keep the access notes to {0} characters.").format(limit), AccessNotesTooLong)
	doc = frappe.get_doc("Address", address)
	doc.custom_access_notes = notes or None
	# A customer may not write to Address in Desk. The caller checked that the address is theirs.
	doc.save(ignore_permissions=True)
	return get_property(address, customer)
