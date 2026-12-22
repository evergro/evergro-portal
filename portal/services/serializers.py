import json
from datetime import date, datetime

import frappe

from portal.services import sign_up_lock, visit_progress

DISPLAY_DATE_FORMAT = "%d %B %Y"
# The mockup joins a time window with an en dash, not a hyphen
RANGE_DASH = "\u2013"


def get_date_fields(value: str | date | datetime | None, display_key: str = "date") -> dict:
	"""A visit's date comes twice: a display string like "Tuesday 8 December" and `isoDate` for sorting and forms.

	No value gives no keys, so an optional date can be merged in with `**` and stays absent."""
	if not value:
		return {}
	parsed = frappe.utils.getdate(value)
	return {display_key: get_visit_date_text(parsed), "isoDate": parsed.isoformat()}


def get_visit_date_text(day: date) -> str:
	"""One style for a visit's date everywhere (spec 041): "Tuesday 8 December", with the year only when it is not
	this year, as the sign-up's first visit day reads."""
	text = f"{day.strftime('%A')} {day.day} {day.strftime('%B')}"
	return text if day.year == frappe.utils.getdate().year else f"{text} {day.year}"


def get_initials(full_name: str) -> str:
	return "".join(word[0] for word in full_name.split()[:2]).upper()


def serialize_customer(
	*,
	name: str,
	first_name: str,
	customer_name: str,
	email: str,
	phone: str,
	birthday: str,
	since: datetime,
	image: str | None,
) -> dict:
	return {
		"name": name,
		"firstName": first_name,
		"customerName": customer_name,
		"email": email,
		"phone": phone,
		"birthday": birthday,
		"since": since.strftime("%B %Y"),
		"avatar": get_initials(name),
		"image": image,
	}


def serialize_customer_account(
	*, customer: str, customer_name: str, is_active: bool, is_by_transfer: bool
) -> dict:
	return {
		"id": customer,
		"name": customer_name,
		"isActive": is_active,
		"isSignUpUnpaid": sign_up_lock.is_sign_up_unpaid(customer),
		"isByTransfer": is_by_transfer,
	}


def format_time(value) -> str | None:
	"""09:10 from a Time value, which Frappe gives as a timedelta or a string."""
	if not value:
		return None
	hours, minutes = str(frappe.utils.to_timedelta(value)).split(":")[:2]
	return f"{int(hours):02d}:{minutes}"


def get_team_text(first_names: list[str]) -> str | None:
	if not first_names:
		return None
	if len(first_names) == 1:
		return first_names[0]
	return f"{', '.join(first_names[:-1])} and {first_names[-1]}"


def serialize_visit(visit, *, property_text: str, service_name: str, new_date=None) -> dict:
	scheduled = frappe.utils.getdate(visit.scheduled_date)
	window = [format_time(visit.window_start), format_time(visit.window_end)]
	first_names = [
		(member.employee_name or "").split(" ")[0] for member in visit.crew if member.employee_name
	]
	new_date_fields = get_date_fields(new_date, "newDate")
	return {
		"id": visit.name,
		**get_date_fields(scheduled),
		"month": scheduled.strftime("%B %Y"),
		"day": scheduled.day,
		"timeWindow": RANGE_DASH.join(part for part in window if part),
		"property": property_text,
		"service": service_name,
		"status": visit.status,
		# Where an Upcoming visit really is (spec 072)
		"progress": visit_progress.get_progress(visit),
		"isAhead": visit_progress.is_ahead(visit),
		"arrival": format_time(visit.arrival_time),
		"finish": format_time(visit.finish_time),
		"summary": visit.summary or None,
		"notes": visit.notes or None,
		"reason": visit.reason or None,
		"newDate": new_date_fields.get("newDate"),
		"newVisitId": visit.rescheduled_to or None,
		# Private files. Frappe serves them to the visit's customer through the Service Visit permission hook
		"beforePhoto": visit.before_photo or None,
		"afterPhoto": visit.after_photo or None,
		"tasks": [row.task for row in visit.tasks],
		"team": get_team_text(first_names),
		"teamNote": visit.team_note or None,
	}


def serialize_property_plan(
	*,
	id: str,
	name: str,
	frequency: str | None,
	status: str,
	subscription: str,
	isEnding: bool,
	endsOnText: str | None,
	pause: dict | None,
	pendingChangeText: str | None,
	canUpgrade: bool,
) -> dict:
	return {
		"id": id,
		"name": name,
		"frequency": frequency,
		"status": status,
		"subscription": subscription,
		"isEnding": isEnding,
		"endsOnText": endsOnText,
		"pause": pause,
		"pendingChangeText": pendingChangeText,
		"canUpgrade": canUpgrade,
	}


def serialize_property(
	*,
	id: str,
	address: str,
	photo: str | None,
	last_visit: str | None,
	plans: list[dict],
	access_notes: str | None,
	latitude: float | None = None,
	longitude: float | None = None,
	lawn_area: float | None = None,
	area_band: str | None = None,
	paving_area: float | None = None,
	beds_area: float | None = None,
	lawn_shapes: str | list | None = None,
	is_lawn_verified: bool | int = False,
	is_band_pricing: bool = False,
	offer: dict | None = None,
) -> dict:
	return {
		"id": id,
		"address": address,
		"photo": photo,
		"lastVisit": last_visit,
		"plans": plans,
		"accessNotes": access_notes or None,
		"latitude": latitude or None,
		"longitude": longitude or None,
		"lawnArea": lawn_area or None,
		"areaBand": area_band or None,
		"pavingArea": paving_area or None,
		"bedsArea": beds_area or None,
		"lawnShapes": (
			json.loads(lawn_shapes) if isinstance(lawn_shapes, str) and lawn_shapes else lawn_shapes
		)
		or [],
		"isLawnVerified": bool(is_lawn_verified),
		"isBandPricing": is_band_pricing,
		"offer": offer,
	}


# Paystack sends brands in lower case, sometimes with spaces around them
CARD_BRANDS = {"visa": "Visa", "mastercard": "Mastercard"}


def serialize_payment_card(card) -> dict:
	brand = (card.brand or card.card_type or "Card").strip()
	month, year = str(card.exp_month or ""), str(card.exp_year or "")
	return {
		"type": CARD_BRANDS.get(brand.lower(), brand.title()),
		"last4": card.last4 or "",
		"expiry": f"{month.zfill(2)}/{year[-2:]}" if month and year else "",
		# Paystack does not return the name on the card
		"cardholder": "",
	}


def get_invoice_status(outstanding_amount: float, due_date) -> str:
	if outstanding_amount <= 0:
		return "Paid"
	if due_date and frappe.utils.getdate(due_date) < frappe.utils.getdate():
		return "Overdue"
	return "Due"


def serialize_invoice_transaction(invoice) -> dict:
	return {
		"id": invoice.name,
		"date": frappe.utils.getdate(invoice.posting_date).strftime(DISPLAY_DATE_FORMAT),
		"amount": invoice.rounded_total or invoice.grand_total,
		"status": get_invoice_status(invoice.outstanding_amount, invoice.due_date),
		"type": "Invoice",
	}


def serialize_payment_transaction(payment) -> dict:
	return {
		"id": payment.name,
		"date": frappe.utils.getdate(payment.posting_date).strftime(DISPLAY_DATE_FORMAT),
		"amount": payment.paid_amount,
		"status": "Paid",
		"type": "Payment",
	}
