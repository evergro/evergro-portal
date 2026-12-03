import frappe
from frappe import _

DOCTYPE = "Customer Notification Setting"
CHANNELS = {"email": "Email", "whatsapp": "WhatsApp", "push": "Push"}
DEFAULTS = {"reminders": True, "completed": True, "invoices": True, "promotions": False, "referrals": True}
# Push is off until the customer allows it on a device (spec 036 Decision 4)
OFF_CHANNELS = {"Push"}


def get_channel(channel: str) -> str:
	"""The route says `email`, the doctype says `Email`. Both are accepted."""
	name = CHANNELS.get(str(channel).lower())
	if not name:
		frappe.throw(_("Unknown channel."), frappe.ValidationError)
	return name


# The channels whose defaults are saved with every customer, so the screen shows what is stored (spec 041 Decision 6).
# Push has no row until a device allows it: no row means off.
SAVED_CHANNELS = ("Email", "WhatsApp")


def get_settings(customer: str, channel: str) -> dict:
	"""The five switches for one channel, as stored; without a row, what the senders use (`is_message_allowed`)."""
	channel = get_channel(channel)
	row = frappe.db.get_value(DOCTYPE, f"{customer}-{channel}", list(DEFAULTS), as_dict=True)
	if row:
		return {kind: bool(row[kind]) for kind in DEFAULTS}
	return {kind: False if channel in OFF_CHANNELS else value for kind, value in DEFAULTS.items()}


def save_defaults(customer: str) -> None:
	"""Stores the default switches for a customer that has none. Safe twice: an existing row is never changed."""
	for channel in SAVED_CHANNELS:
		get_or_create_row(customer, channel)


def save_defaults_for_new_customer(doc, method=None) -> None:
	"""Customer after_insert: a new customer's notification screen shows saved settings (spec 041)."""
	save_defaults(doc.name)


def get_or_create_row(customer: str, channel: str):
	name = f"{customer}-{channel}"
	if frappe.db.exists(DOCTYPE, name):
		return frappe.get_doc(DOCTYPE, name)
	return frappe.get_doc(
		{
			"doctype": DOCTYPE,
			"customer": customer,
			"channel": channel,
			**{kind: int(on) for kind, on in DEFAULTS.items()},
		}
	).insert(ignore_permissions=True)


def save_settings(customer: str, channel: str, settings: dict) -> dict:
	assert_valid_settings(settings)
	row = get_or_create_row(customer, get_channel(channel))
	row.update({kind: int(value) for kind, value in settings.items()})
	row.save(ignore_permissions=True)
	return {kind: bool(row.get(kind)) for kind in DEFAULTS}


def assert_valid_settings(settings) -> None:
	if not isinstance(settings, dict):
		frappe.throw(_("Settings must be a set of switches."), frappe.ValidationError)
	unknown = set(settings) - set(DEFAULTS)
	if unknown:
		frappe.throw(_("Unknown setting: {0}").format(", ".join(sorted(unknown))), frappe.ValidationError)
	if not all(isinstance(value, bool) for value in settings.values()):
		frappe.throw(_("Each setting must be on or off."), frappe.ValidationError)


def is_message_allowed(customer: str, channel: str, kind: str) -> bool:
	"""Whether the customer wants this kind of message on this channel. No row means the defaults.

	The sender (Frappe notification or n8n) calls this before it sends."""
	if kind not in DEFAULTS:
		frappe.throw(_("Unknown kind of message."), frappe.ValidationError)
	channel = get_channel(channel)
	value = frappe.db.get_value(DOCTYPE, f"{customer}-{channel}", kind)
	if value is None:
		return False if channel in OFF_CHANNELS else DEFAULTS[kind]
	return bool(value)
