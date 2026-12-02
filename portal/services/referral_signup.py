import re

import frappe
from frappe import _
from frappe.utils import validate_email_address

from portal.services.profile import SOUTH_AFRICAN_MOBILE

CODE_PATTERN = re.compile(r"^[A-Z]{1,40}\d{3}$")
FREQUENCIES = ("Weekly", "Fortnightly")
LEAD_SOURCE = "Referral"
MAX_TEXT_LENGTH = 140


class InvalidReferralDetails(frappe.ValidationError):
	pass


def get_referrer_first_name(code: str) -> str | None:
	"""Only the first name, nothing else about the referrer. None for any code that is not a customer's."""
	customer = get_referrer(code)
	if not customer:
		return None
	return (frappe.db.get_value("Customer", customer, "customer_name") or "").split()[0].title() or None


def get_referrer(code: str) -> str | None:
	code = (code or "").strip().upper()
	if not CODE_PATTERN.match(code):
		return None
	return frappe.db.get_value("Customer", {"custom_referral_code": code}, "name")


def submit_referral(code: str, details: dict, campaign: str | None = None) -> None:
	"""A lead for the office, and a Pending referral when the code is a customer's. The answer never says which."""
	friend = get_valid_details(details)
	if not frappe.db.exists("DocType", "CRM Lead"):
		frappe.throw(_("We cannot take your details right now. Please phone us."))
	referrer = get_referrer(code)
	lead = find_lead(friend) or make_lead(friend)
	add_lead_note(lead, friend, code if referrer else None)
	if referrer:
		add_pending_referral(referrer, lead, friend["name"], get_referral_campaign(campaign))


def get_valid_details(details: dict) -> dict:
	friend = {
		key: (details.get(key) or "").strip() for key in ("name", "phone", "email", "address", "suburb")
	}
	friend["frequency"] = (details.get("frequency") or "").strip().title()
	if not friend["name"] or any(len(value) > MAX_TEXT_LENGTH for value in friend.values()):
		frappe.throw(_("Please tell us your name."), InvalidReferralDetails)
	match = SOUTH_AFRICAN_MOBILE.match(re.sub(r"[\s()-]", "", friend["phone"]))
	if not match:
		frappe.throw(_("Enter a South African mobile number, like 082 123 4567."), InvalidReferralDetails)
	friend["phone"] = "0" + match.group(1)
	if not validate_email_address(friend["email"]):
		frappe.throw(_("Enter a valid email address."), InvalidReferralDetails)
	if not friend["address"] or not friend["suburb"]:
		frappe.throw(_("Please give your street address and suburb."), InvalidReferralDetails)
	validate_place(details, friend)
	if friend["frequency"] not in FREQUENCIES:
		frappe.throw(_("Choose weekly or fortnightly."), InvalidReferralDetails)
	return friend


def validate_place(details: dict, friend: dict) -> None:
	"""The offer flow also asks for city and a South African postal code (4 digits). Referrals do not send them."""
	if "city" not in details and "postal_code" not in details:
		return
	friend["city"] = (details.get("city") or "").strip()
	friend["postal_code"] = (details.get("postal_code") or "").strip()
	if not friend["city"] or len(friend["city"]) > MAX_TEXT_LENGTH:
		frappe.throw(_("Please give your city."), InvalidReferralDetails)
	if not re.fullmatch(r"\d{4}", friend["postal_code"]):
		frappe.throw(_("Enter a 4 digit postal code, like 2196."), InvalidReferralDetails)


def find_lead(friend: dict) -> str | None:
	"""The same person is matched by phone or email, so a referral never makes a second lead."""
	for field, value in (
		("mobile_no", friend["phone"]),
		("phone", friend["phone"]),
		("email", friend["email"]),
	):
		lead = frappe.db.get_value("CRM Lead", {field: value}, "name")
		if lead:
			return lead
	return None


def make_lead(friend: dict, source: str = LEAD_SOURCE) -> str:
	if not frappe.db.exists("CRM Lead Source", source):
		frappe.get_doc({"doctype": "CRM Lead Source", "source_name": source}).insert(ignore_permissions=True)
	first_name, _separator, last_name = friend["name"].partition(" ")
	lead = frappe.get_doc(
		{
			"doctype": "CRM Lead",
			"first_name": first_name,
			"last_name": last_name,
			"email": friend["email"],
			"mobile_no": friend["phone"],
			"source": source,
		}
	)
	lead.insert(ignore_permissions=True)
	return lead.name


def add_lead_note(lead: str, friend: dict, code: str | None) -> None:
	content = (
		f"<p>Referral code: {frappe.utils.escape_html(code) if code else 'none that matches a customer'}</p>"
		f"<p>Address: {frappe.utils.escape_html(friend['address'])}, {frappe.utils.escape_html(friend['suburb'])}</p>"
		f"<p>Visits: {friend['frequency']}</p>"
	)
	add_note(lead, _("Referral page"), content)


def add_note(lead: str, title: str, content: str) -> None:
	frappe.get_doc(
		{
			"doctype": "FCRM Note",
			"title": title,
			"content": content,
			"reference_doctype": "CRM Lead",
			"reference_docname": lead,
		}
	).insert(ignore_permissions=True)


def get_referral_campaign(slug: str | None) -> str | None:
	"""The running Referral discount Campaign behind a page address, else none, so the Settings percent applies."""
	from portal.services import offers

	name = offers.find_campaign_name(slug) if slug else None
	if not name or not offers.get_offer(slug)["isActive"]:
		return None
	return (
		name if frappe.db.get_value("Campaign", name, "custom_reward_type") == "Referral discount" else None
	)


def add_pending_referral(referrer: str, lead: str, friend_name: str, campaign: str | None = None) -> None:
	if frappe.db.exists("Customer Referral", {"referrer": referrer, "crm_lead": lead}):
		return
	frappe.get_doc(
		{
			"doctype": "Customer Referral",
			"referrer": referrer,
			"referred_name": friend_name,
			"crm_lead": lead,
			"campaign": campaign,
		}
	).insert(ignore_permissions=True)
