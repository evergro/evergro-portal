"""The parts every customer message shares: the security line, the body blocks and the links (spec 061, Decisions 35 to 38;
spec 068).

Notifications call these from their Jinja body, so a wording or a colour changes in one place."""

import frappe
from frappe import _
from frappe.utils import get_url

SETTINGS = "Evergro Portal Settings"
SECURITY_TEMPLATES = {"sensitive": "Security Line Sensitive", "standard": "Security Line Standard"}
BUTTON_COLOUR = "#073b24"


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


def escape(value) -> str:
	return frappe.utils.escape_html(str("" if value is None else value))


def get_fill(colour: str) -> str:
	"""A background colour with a gradient beside it, which stops a mail app's dark mode from turning it around."""
	return f"background-color:{colour};background-image:linear-gradient({colour},{colour});"


def get_link_button(label: str, url: str, colours: str) -> str:
	return (
		f'<p><a href="{escape(url)}" style="{colours}padding:11px 20px;border-radius:6px;font-weight:bold;'
		f'text-decoration:none;display:inline-block">{escape(label)}</a></p>'
	)


def get_button(label: str, url: str) -> str:
	"""The one call to action of a message."""
	fill = get_fill(BUTTON_COLOUR)
	return get_link_button(label, url, f"{fill}color:#ffffff;border:2px solid {BUTTON_COLOUR};")


def get_secondary_button(label: str, url: str) -> str:
	"""A second thing to do, outlined so the main button stays the main one."""
	fill = get_fill("#ffffff")
	return get_link_button(label, url, f"{fill}color:{BUTTON_COLOUR};border:2px solid {BUTTON_COLOUR};")


def get_heading(text: str) -> str:
	return f'<h1 style="margin:0 0 16px 0;color:{BUTTON_COLOUR};font-size:22px;line-height:1.3">{escape(text)}</h1>'


def get_preheader(text: str) -> str:
	"""The line a mail app shows beside the subject. It is not seen in the email: the shell puts it first."""
	return (
		'<div class="evergro-preheader" style="display:none;max-height:0;overflow:hidden;opacity:0;'
		f'font-size:1px;line-height:1px;color:#f4f7f3">{escape(text)}</div>'
	)


def get_box(inside: str, style: str) -> str:
	return (
		'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
		f'style="margin:0 0 18px 0;{style}">{inside}</table>'
	)


def get_summary_box(rows) -> str:
	"""Label and value pairs, from a list of pairs or a dict: what was quoted, paid or booked at a glance."""
	cells = "".join(
		f'<tr><td valign="top" style="padding:7px 16px;color:#5b6b62;font-size:13px">{escape(label)}</td>'
		f'<td valign="top" align="right" style="padding:7px 16px;font-weight:bold;text-align:right">{escape(value)}</td></tr>'
		for label, value in (rows.items() if isinstance(rows, dict) else rows)
	)
	return get_box(cells, f"{get_fill('#f4f7f3')}border-radius:10px;")


def get_steps(steps) -> str:
	"""Numbered steps. Each is a text, or a pair of a short title and a text."""
	rows = []
	for number, step in enumerate(steps, start=1):
		title, text = step if isinstance(step, list | tuple) else (None, step)
		heading = f"<strong>{escape(title)}</strong><br>" if title else ""
		rows.append(
			'<tr><td width="28" valign="top" style="width:28px;padding:0 12px 12px 0">'
			'<table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr><td width="28" height="28" '
			f'align="center" style="width:28px;height:28px;border-radius:50%;{get_fill(BUTTON_COLOUR)}color:#ffffff;'
			f'font-size:13px;font-weight:bold;line-height:28px">{number}</td></tr></table></td>'
			f'<td valign="top" style="padding:2px 0 12px 0">{heading}{escape(text)}</td></tr>'
		)
	return get_box("".join(rows), "")


def get_panel(heading: str, text: str, button_label: str | None = None, button_url: str | None = None) -> str:
	"""A set-apart block for a second subject, such as Tell a friend, with its own outlined button."""
	button = get_secondary_button(button_label, button_url) if button_label and button_url else ""
	cell = (
		'<tr><td style="padding:18px">'
		f'<strong style="color:{BUTTON_COLOUR};font-size:16px">{escape(heading)}</strong>'
		f"<p>{escape(text)}</p>{button}</td></tr>"
	)
	return get_box(cell, f"{get_fill('#fbf9e0')}border-left:4px solid #e5d403;border-radius:10px;")


def get_referral_link(customer: str) -> str:
	from portal.services import referrals

	return f"{get_url(allow_header_override=False)}/refer/{referrals.get_or_create_code(customer)}"


def get_referral_offer_link() -> str:
	"""The running referral offer, for a person who has no code of their own yet (a lead on the waitlist)."""
	from portal.services import referral_signup

	return get_url(referral_signup.get_referral_redirect(""), allow_header_override=False)
