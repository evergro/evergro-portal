import frappe
from frappe.utils import add_days, getdate, nowdate

from portal.services import (
	birthday_month,
	card_prompt,
	payment_alert,
	quote_portal,
	visit_hold,
	visit_progress,
	visits,
)
from portal.services.profile import get_first_name

# A reschedule shows from this many days before the original date
RESCHEDULE_NOTICE_DAYS = 7
# A skipped visit shows until this many days after its date
SKIPPED_NOTICE_DAYS = 2
# The guide on Home is closed for good by a standard per user default, so it follows the person to any device
GUIDE_DISMISSED_DEFAULT = "portal_home_guide_dismissed"


def get_home(customer: str) -> dict:
	"""Everything Home shows, in one request. The greeting names the person (the User), not the customer."""
	user = frappe.db.get_value("User", frappe.session.user, ["first_name", "full_name"], as_dict=True)
	checklist = get_checklist(customer)
	is_shown = is_guide_open(checklist)
	return {
		"firstName": get_first_name(user),
		"nextVisit": get_next_visit(customer),
		"lastVisit": get_last_visit(customer),
		"notice": get_notice(customer),
		"checklist": checklist,
		"isGuideShown": is_shown,
		"birthdayMonth": birthday_month.get_birthday_month(customer),
		"openQuote": quote_portal.get_open_quote_card(customer),
		"isOnHold": visit_hold.is_held(customer),
		"cardPrompt": card_prompt.get_card_prompt(customer, checklist, is_shown),
		"paymentAlert": payment_alert.get_payment_alert(customer),
	}


def get_checklist(customer: str) -> dict:
	"""What the customer has set up, read from the data and not remembered on the device."""
	is_by_transfer = card_prompt.pays_by_transfer(customer)
	return {
		"account": True,
		"profile": has_profile(),
		"property": has_measured_property(customer),
		"contact": has_chosen_contact_method(customer),
		"accessNotes": has_access_notes(customer),
		# None: the step does not apply, as both are about paying by card
		"card": None if is_by_transfer else has_active_card(customer),
		"billingDay": None
		if is_by_transfer
		else bool(frappe.db.get_value("Customer", customer, "custom_billing_day")),
	}


def is_guide_shown(customer: str) -> bool:
	return is_guide_open(get_checklist(customer))


def is_guide_open(checklist: dict) -> bool:
	return any(done is False for done in checklist.values()) and not is_guide_dismissed()


def has_profile() -> bool:
	"""The person's mobile number is what the crew and the office phone."""
	return bool(frappe.db.get_value("User", frappe.session.user, "mobile_no"))


def has_measured_property(customer: str) -> bool:
	"""A property with a map pin and a lawn area, which the price and the route need."""
	linked = frappe.get_all(
		"Dynamic Link",
		filters={"parenttype": "Address", "link_doctype": "Customer", "link_name": customer},
		pluck="parent",
	)
	return bool(
		linked
		and frappe.db.exists(
			"Address",
			{
				"name": ["in", linked],
				"disabled": 0,
				"custom_latitude": ["!=", 0],
				"custom_lawn_area": [">", 0],
			},
		)
	)


def is_guide_dismissed() -> bool:
	return bool(frappe.defaults.get_user_default(GUIDE_DISMISSED_DEFAULT, frappe.session.user))


def dismiss_guide() -> None:
	frappe.defaults.set_user_default(GUIDE_DISMISSED_DEFAULT, 1, frappe.session.user)


def has_chosen_contact_method(customer: str) -> bool:
	"""A row is made when a channel is first opened, so only a saved one (changed after it was made) counts."""
	setting = frappe.qb.DocType("Customer Notification Setting")
	query = (
		frappe.qb.from_(setting)
		.select(setting.name)
		.where(setting.customer == customer)
		.where(setting.modified > setting.creation)
		.limit(1)
	)
	return bool(query.run())


def has_access_notes(customer: str) -> bool:
	linked = frappe.get_all(
		"Dynamic Link",
		filters={"parenttype": "Address", "link_doctype": "Customer", "link_name": customer},
		pluck="parent",
	)
	return bool(
		linked
		and frappe.db.exists(
			"Address", {"name": ["in", linked], "disabled": 0, "custom_access_notes": ["!=", ""]}
		)
	)


def has_active_card(customer: str) -> bool:
	# Only the existence is checked, so the card's authorization code is never read
	return bool(frappe.db.exists("Paystack Customer Authorization", {"customer": customer, "active": 1}))


def get_next_visit(customer: str) -> dict | None:
	name = visit_progress.get_next_visit_name(customer)
	return visits.get_visit(name) if name else None


def get_last_visit(customer: str) -> dict | None:
	return get_first_visit(customer, {"status": "Completed"}, "scheduled_date desc, window_start desc")


def get_first_visit(customer: str, filters: dict, order_by: str) -> dict | None:
	names = frappe.get_all(
		"Service Visit",
		filters={"customer": customer, **filters},
		order_by=order_by,
		limit=1,
		pluck="name",
	)
	return visits.get_visit(names[0]) if names else None


def get_notice(customer: str) -> dict | None:
	"""The rescheduled or skipped visit to tell the customer about. When there are several, the soonest one."""
	candidates = [*get_rescheduled_for_notice(customer), *get_skipped_for_notice(customer)]
	if not candidates:
		return None
	return visits.get_visit(min(candidates, key=lambda visit: (getdate(visit[1]), visit[0]))[0])


def get_rescheduled_for_notice(customer: str):
	"""From a week before the original date until the new date has passed, however the new visit ended."""
	today = getdate(nowdate())
	visit, new_visit = frappe.qb.DocType("Service Visit"), frappe.qb.DocType("Service Visit").as_("new_visit")
	query = (
		frappe.qb.from_(visit)
		.join(new_visit)
		.on(new_visit.name == visit.rescheduled_to)
		.select(visit.name, visit.scheduled_date)
		.where(visit.customer == customer)
		.where(visit.status == "Rescheduled")
		.where(visit.scheduled_date <= add_days(today, RESCHEDULE_NOTICE_DAYS))
		.where(new_visit.scheduled_date >= today)
	)
	return query.run()


def get_skipped_for_notice(customer: str):
	return frappe.get_all(
		"Service Visit",
		filters={
			"customer": customer,
			"status": "Skipped",
			"scheduled_date": [">=", add_days(nowdate(), -SKIPPED_NOTICE_DAYS)],
		},
		fields=["name", "scheduled_date"],
		as_list=True,
	)
