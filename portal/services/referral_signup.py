"""A friend who opens a customer's referral link: the offer flow it opens, and the referral their sign-up or request
records (spec 010, spec 032). Also the lead helpers every offer outcome shares."""

import re
from urllib.parse import quote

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
	"""Only the first name, nothing else about the referrer (POPIA). None for any code that is not a customer's."""
	customer = get_referrer(code)
	if not customer:
		return None
	return (frappe.db.get_value("Customer", customer, "customer_name") or "").split()[0].title() or None


def get_referrer(code) -> str | None:
	code = code.strip().upper() if isinstance(code, str) else ""
	if not CODE_PATTERN.match(code):
		return None
	return frappe.db.get_value("Customer", {"custom_referral_code": code}, "name")


def get_valid_details(details: dict) -> dict:
	friend = {
		key: (details.get(key) or "").strip() for key in ("name", "phone", "email", "address", "suburb")
	}
	friend["frequency"] = (details.get("frequency") or "").strip().title()
	if not friend["name"] or any(len(value) > MAX_TEXT_LENGTH for value in friend.values()):
		frappe.throw(_("Please tell us your name."), InvalidReferralDetails)
	friend["phone"] = get_local_mobile(friend["phone"])
	if not friend["phone"]:
		frappe.throw(_("Enter a South African mobile number, like 082 123 4567."), InvalidReferralDetails)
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
		frappe.throw(_("Enter a 4 digit postal code, like 1449."), InvalidReferralDetails)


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


def get_referral_redirect(code) -> str:
	"""Where `/refer/<code>` sends a friend: the running referral Campaign's offer, else the standard page. The code goes
	along whatever it is, so the address never tells whether a code is a customer's (Decision 1 and 2)."""
	from portal.services import offers

	slug = find_referral_slug() or offers.STANDARD_SLUG
	code = code.strip()[:MAX_TEXT_LENGTH] if isinstance(code, str) else ""
	return f"/offer/{slug}?ref={quote(code)}" if code else f"/offer/{slug}"


def find_referral_slug() -> str | None:
	"""The running Referral discount Campaign for new clients with the latest start date."""
	from portal.services import offers

	campaigns = frappe.get_all(
		"Campaign",
		filters={"custom_reward_type": offers.REFERRAL_DISCOUNT, "custom_audience": "New clients"},
		fields=["custom_slug", "custom_start_date", "custom_end_date"],
		order_by="custom_start_date desc, creation desc",
	)
	return next((row.custom_slug for row in campaigns if row.custom_slug and offers.is_running(row)), None)


def is_referrer(referrer: str, person: dict) -> bool:
	"""Whether the friend's phone or email is the referrer's own, on a contact or a login of the customer."""
	contacts = frappe.get_all(
		"Dynamic Link",
		filters={"parenttype": "Contact", "link_doctype": "Customer", "link_name": referrer},
		pluck="parent",
	)
	users = frappe.get_all("Portal User", filters={"parent": referrer}, pluck="user")
	emails = set(frappe.get_all("Contact Email", {"parent": ["in", contacts or [""]]}, pluck="email_id"))
	phones = set(frappe.get_all("Contact Phone", {"parent": ["in", contacts or [""]]}, pluck="phone"))
	for user in frappe.get_all("User", {"name": ["in", users or [""]]}, ["email", "mobile_no"]):
		emails.add(user.email)
		phones.add(user.mobile_no)
	return person["email"].lower() in {email.lower() for email in emails if email} or person["phone"] in {
		get_local_mobile(phone) for phone in phones
	}


def get_local_mobile(phone: str | None) -> str:
	"""A South African mobile as 0XXXXXXXXX, the form the details step stores."""
	match = SOUTH_AFRICAN_MOBILE.match(re.sub(r"[\s()-]", "", phone or ""))
	return "0" + match.group(1) if match else ""


def get_friend_referrer(code, person: dict) -> str | None:
	"""The customer behind a valid code, or None when there is none or the friend is that customer (Decision 4)."""
	referrer = get_referrer(code)
	return None if not referrer or is_referrer(referrer, person) else referrer


def add_signed_up_referral(code, slug: str, lead: str, customer: str, name: str) -> None:
	"""A friend who signed up is Signed up at once. A Pending referral this lead already has (a quote request, the old
	form) is completed rather than a second one made, so the first referrer keeps the friend."""
	existing = frappe.db.get_value(
		"Customer Referral", {"crm_lead": lead, "referred_customer": ["is", "not set"]}, "name"
	)
	if existing:
		referral = frappe.get_doc("Customer Referral", existing)
		referral.referred_customer = customer
		referral.save(ignore_permissions=True)
		return
	referrer = get_referrer(code)
	if not referrer:
		return
	frappe.get_doc(
		{
			"doctype": "Customer Referral",
			"referrer": referrer,
			"referred_name": name,
			"referred_customer": customer,
			"crm_lead": lead,
			"campaign": get_referral_campaign(slug),
		}
	).insert(ignore_permissions=True)


def add_lead_referral(code, slug: str, lead: str, person: dict) -> None:
	"""A quote or waitlist request through a referral link: a Pending referral, as the old form made (Decision 3). A
	friend whose details are the referrer's own gets no referral, but the lead stays for the office."""
	referrer = get_friend_referrer(code, person)
	if referrer:
		add_pending_referral(referrer, lead, person["name"], get_referral_campaign(slug))


REFERRAL_CAMPAIGN = "Refer a friend"
REFERRAL_DEALS = [{"deal_type": "Free first cut", "label": "Your first cut is free"}]
REFERRAL_HEADLINE = "Your first cut is on us"
REFERRAL_TEXT = "A neighbour sent you this. See your price in a minute. Your first cut is free unless the lawn needs a clean-up."
# DRAFT for lawyer review (build order item 17g), before the business's general terms
REFERRAL_TERMS = """
<h3>Who this offer is for</h3>
<p>This offer is for new clients invited by an Evergro customer. Your first cut is free unless you choose a clean-up first, because a lawn that needs a clean-up is not a normal cut. The customer who invited you gets a discount on their own visits while you are an active, paying client.</p>
"""


def get_referral_terms(is_seeded_text: bool = False) -> str:
	"""The referral rules before the business's terms. `is_seeded_text`: as first seeded, before spec 045's clauses."""
	from portal.services import offer_catalogue

	if is_seeded_text:
		return REFERRAL_TERMS.strip() + offer_catalogue.SEEDED_STANDARD_TERMS.strip()
	return offer_catalogue.with_service_terms(
		REFERRAL_TERMS.strip() + offer_catalogue.SEEDED_STANDARD_TERMS.strip()
	)


def seed_referral_campaign() -> None:
	"""The referral offer (spec 032 Decision 8), only when no Referral discount Campaign exists. The percent and cap are
	the settings' values now; staff edit the Campaign in Desk afterwards."""
	from portal.services import offer_catalogue, offer_questions, offers

	if frappe.db.exists("Campaign", {"custom_reward_type": offers.REFERRAL_DISCOUNT}):
		return
	settings = frappe.get_single("Evergro Portal Settings")
	frappe.get_doc(
		{
			"doctype": "Campaign",
			"campaign_name": REFERRAL_CAMPAIGN,
			"naming_series": "SAL-CAM-.YYYY.-",
			"custom_audience": "New clients",
			"custom_reward_type": offers.REFERRAL_DISCOUNT,
			"custom_referral_percent": settings.referral_percent_per_friend or 10,
			"custom_referral_cap": settings.referral_percent_cap or 100,
			"custom_headline": REFERRAL_HEADLINE,
			"custom_offer_text": REFERRAL_TEXT,
			"custom_call_to_action": "Get my price",
			"custom_terms": get_referral_terms(),
		}
	).insert(ignore_permissions=True)
	offer_questions.seed_questions(REFERRAL_CAMPAIGN, REFERRAL_DEALS)
