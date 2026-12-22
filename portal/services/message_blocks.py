"""The parts every customer message shares: the security line, the button and the links (spec 061, Decisions 35 to 38).

Notifications call these from their Jinja body, so a wording or a colour changes in one place."""

import frappe
from frappe import _
from frappe.utils import get_url

SETTINGS = "Evergro Portal Settings"
SECURITY_TEMPLATES = {"sensitive": "Security Line Sensitive", "standard": "Security Line Standard"}
# The same green and gradient as the Portal Invite button, which the dark mode test guards
BUTTON_COLOUR = "#1f7a4d"


def get_money(amount) -> str:
	"""R1 250,00, the one way a message writes rand (a Jinja method; the Python senders use the same function)."""
	from portal.services.notification_events import get_money as write_money

	return write_money(amount)


def get_first_name(full_name: str | None) -> str:
	"""The first word of a name, or "there" when there is none, for "Hi {name},"."""
	words = (full_name or "").split()
	return words[0] if words else _("there")


def get_date_text(date) -> str:
	"""Tuesday 5 January, with the year only when it is not this year: the one way a message writes a day."""
	from frappe.utils import getdate

	from portal.services.serializers import get_visit_date_text

	return get_visit_date_text(getdate(date)) if date else ""


def get_place_word(customer_group: str | None) -> str:
	"""A home is a yard and a business is a property (owner, 2026-12-22)."""
	return _("property") if "commercial" in (customer_group or "").lower() else _("yard")


def get_support_phone() -> str:
	"""The setting, else the company's own number, so no number is written in a message."""
	phone = frappe.db.get_single_value(SETTINGS, "support_phone")
	if phone:
		return phone
	company = frappe.db.get_single_value("Global Defaults", "default_company")
	return (frappe.db.get_value("Company", company, "phone_no") if company else None) or ""


def get_portal_url() -> str:
	return frappe.db.get_single_value(SETTINGS, "portal_url") or get_url(
		"/portal", allow_header_override=False
	)


def get_portal_link(path: str = "") -> str:
	"""A portal page for a customer who may not be logged in: the portal sends a guest to the login and then back."""
	if not path:
		return get_portal_url()
	return get_url(path, allow_header_override=False)


def get_security_line(tier: str) -> str:
	"""`sensitive` for a password, card, email, phone or cancel change; `standard` for the other account changes."""
	name = SECURITY_TEMPLATES.get(tier)
	if not name:
		frappe.throw(_("Unknown security line: {0}").format(tier), frappe.ValidationError)
	template = frappe.get_doc("Email Template", name)
	return template.get_formatted_response(
		{"portal_url": get_portal_url(), "support_phone": get_support_phone()}
	)


def get_button(label: str, url: str) -> str:
	"""One call-to-action. The gradient beside the colour stops a mail app's dark mode from turning it white."""
	return (
		f'<p><a href="{frappe.utils.escape_html(url)}" style="background:{BUTTON_COLOUR};'
		f"background-image:linear-gradient({BUTTON_COLOUR},{BUTTON_COLOUR});color:#ffffff;padding:10px 18px;"
		f'border-radius:6px;text-decoration:none;display:inline-block">{frappe.utils.escape_html(label)}</a></p>'
	)


def get_referral_link(customer: str) -> str:
	from portal.services import referrals

	return f"{get_url(allow_header_override=False)}/refer/{referrals.get_or_create_code(customer)}"


def get_referral_offer_link() -> str:
	"""The running referral offer, for a person who has no code of their own yet (a lead on the waitlist)."""
	from portal.services import referral_signup

	return get_url(referral_signup.get_referral_redirect(""), allow_header_override=False)
