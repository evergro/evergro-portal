"""The defaults a new customer, quote and invoice read (spec 046): payment terms, price list, territory and terms.

Production got them by hand on 2026-12-05. The patches fill them on every other site, only where a value is empty, and
the setup guide's step **Set customer defaults** ticks from `has_customer_defaults`."""

import frappe
from frappe import _
from frappe.utils import flt
from frappe.utils.nestedset import get_root_of

from portal.services.lead_customer import RESIDENTIAL, get_residential_group
from portal.services.properties import SERVICE

DUE_ON_RECEIPT = "Due on Receipt"
STANDARD_SELLING = "Standard Selling"
SOUTH_AFRICA = "South Africa"
SETTINGS = "Evergro Portal Settings"
SETTINGS_DEFAULTS = ("fortnightly_uplift_percent", "weed_control_rate_per_square_metre")
QUOTATION_TERMS_NAME = "Standard Quotation Terms"
INVOICE_TERMS_NAME = "Standard Invoice Terms"

QUOTATION_TERMS_TEMPLATE = """<h3>Quotation terms</h3>
<p><strong>Validity.</strong> This quotation is valid for 30 days.</p>
<p><strong>Once-off work.</strong> {once_off_payment} The balance is due within 7 days of completion.</p>
<p><strong>Regular garden care.</strong> Billed monthly in advance on your billing day. You can ask to move a visit up to 48 hours before it, skip a visit any time before it starts (the price does not change), and cancel with 4 weeks' written notice.</p>
<p><strong>Scope.</strong> Only the work listed in this quotation is included. Extra work asked for on site is quoted separately.</p>
<p><strong>Materials.</strong> Material prices follow our suppliers' prices on the day we buy them.</p>
<p><strong>Access.</strong> Please give us safe, clear access and keep dogs away from the work area. If we cannot get in, the visit is forfeited.</p>
<p><strong>Weather.</strong> If rain or unsafe weather stops work, we come back within 3 working days where we can and tell you first.</p>
<p><strong>Care for your property.</strong> We take reasonable care. Please tell us about any damage that is already there before we start.</p>"""

INVOICE_TERMS = """<h3>Invoice terms</h3>
<p><strong>When it is due.</strong> This invoice is due on the date shown, which is your billing day.</p>
<p><strong>Reminders and late payment.</strong> We send a reminder 3, 7 and 14 days after the due date. On the 14th day a once-off late fee of 10% of the invoice is added, and visits are paused until the account is paid. Paused visits are not refunded.</p>
<p><strong>Questions.</strong> Please raise any query about this invoice within 7 days of its date.</p>"""


def get_quotation_terms() -> str:
	"""The deposit rule reads the settings, so the terms and the quote page cannot disagree."""
	percent, threshold = (
		flt(frappe.db.get_single_value(SETTINGS, field))
		for field in ("quote_deposit_percent", "quote_deposit_threshold")
	)
	once_off_payment = _(
		"A {0}% deposit secures the booking and buys the materials when the total is above R{1}. A total of R{1} or less is paid in full when you accept."
	).format(f"{percent:g}", f"{threshold:,.0f}")
	return QUOTATION_TERMS_TEMPLATE.format(once_off_payment=once_off_payment)


def get_default_company() -> str | None:
	return frappe.defaults.get_global_default("company")


def make_due_on_receipt() -> str:
	if not frappe.db.exists("Payment Terms Template", DUE_ON_RECEIPT):
		frappe.get_doc(
			{
				"doctype": "Payment Terms Template",
				"template_name": DUE_ON_RECEIPT,
				"terms": [
					{
						"description": DUE_ON_RECEIPT,
						"invoice_portion": 100,
						"due_date_based_on": "Day(s) after invoice date",
						"credit_days": 0,
					}
				],
			}
		).insert(ignore_permissions=True)
	return DUE_ON_RECEIPT


def make_south_africa() -> str:
	if not frappe.db.exists("Territory", SOUTH_AFRICA):
		frappe.get_doc(
			{
				"doctype": "Territory",
				"territory_name": SOUTH_AFRICA,
				"parent_territory": get_root_of("Territory"),
			}
		).insert(ignore_permissions=True)
	return SOUTH_AFRICA


def make_standard_terms() -> None:
	"""Made when missing; terms staff already have are never rewritten."""
	for name, html in ((QUOTATION_TERMS_NAME, get_quotation_terms()), (INVOICE_TERMS_NAME, INVOICE_TERMS)):
		if not frappe.db.exists("Terms and Conditions", name):
			frappe.get_doc(
				{"doctype": "Terms and Conditions", "title": name, "terms": html, "selling": 1, "buying": 0}
			).insert(ignore_permissions=True)


def fill_value(doctype: str, name: str, field: str, value) -> None:
	if not frappe.db.get_value(doctype, name, field):
		frappe.db.set_value(doctype, name, field, value)


def fill_company_defaults() -> None:
	company = get_default_company()
	if company:
		fill_value("Company", company, "payment_terms", make_due_on_receipt())


def fill_company_selling_terms() -> None:
	company = get_default_company()
	if company and frappe.db.exists("Terms and Conditions", QUOTATION_TERMS_NAME):
		fill_value("Company", company, "default_selling_terms", QUOTATION_TERMS_NAME)


def fill_group_defaults() -> None:
	if not get_root_of("Customer Group"):
		return
	group = get_residential_group()
	fill_value("Customer Group", group, "payment_terms", make_due_on_receipt())
	if frappe.db.exists("Price List", STANDARD_SELLING):
		fill_value("Customer Group", group, "default_price_list", STANDARD_SELLING)


def fill_selling_and_accounts_defaults() -> None:
	"""ERPNext's install value All Territories is no one's choice, so it counts as empty (spec 046 Decision 1)."""
	root = get_root_of("Territory")
	if root and frappe.db.get_single_value("Selling Settings", "territory") in (None, "", root):
		frappe.db.set_single_value("Selling Settings", "territory", make_south_africa())
	if not frappe.db.get_single_value("Accounts Settings", "automatically_fetch_payment_terms"):
		frappe.db.set_single_value("Accounts Settings", "automatically_fetch_payment_terms", 1)


def fill_default_customer_group() -> None:
	"""A Customer ERPNext makes from a Lead gets the default customer group, which Selling Settings stores when it is
	saved. The install value is the root group, which is no one's choice, so it counts as empty and becomes Residential
	(spec 062 Decision 8). A group someone chose is kept."""
	root = get_root_of("Customer Group")
	if not root:
		return
	chosen = frappe.db.get_single_value("Selling Settings", "customer_group")
	group = chosen if chosen not in (None, "", root) else get_residential_group()
	if frappe.db.get_default("customer_group") == group and chosen == group:
		return
	settings = frappe.get_doc("Selling Settings")
	settings.customer_group = group
	settings.save(ignore_permissions=True)


def keep_defaults_after_test_setup() -> None:
	"""Runs after ERPNext's test setup, which resets the customer group and territory to their root groups. A root group
	cannot be a customer's group, so every sign-up on that site would then fail with "Cannot select a Group type"."""
	fill_default_customer_group()
	fill_selling_and_accounts_defaults()
	frappe.db.commit()


def fill_portal_settings() -> None:
	"""The migrate that added these fields stored 0, so 0 counts as not set (spec 046 Decision 4)."""
	meta = frappe.get_meta(SETTINGS)
	for field in SETTINGS_DEFAULTS:
		if not flt(frappe.db.get_single_value(SETTINGS, field)):
			frappe.db.set_single_value(SETTINGS, field, flt(meta.get_field(field).default))


def has_customer_defaults() -> bool:
	"""Every default of spec 046 Decision 8 is set. The fortnightly uplift is not checked: 0 is a real choice."""
	company = get_default_company()
	if not company:
		return False
	territory = frappe.db.get_single_value("Selling Settings", "territory")
	values = [
		*(frappe.db.get_value("Company", company, ["payment_terms", "default_selling_terms"]) or (None,)),
		*(
			frappe.db.get_value("Customer Group", RESIDENTIAL, ["payment_terms", "default_price_list"])
			or (None,)
		),
		territory != get_root_of("Territory") and territory,
		frappe.db.get_single_value("Accounts Settings", "automatically_fetch_payment_terms"),
		frappe.db.exists("Terms and Conditions", INVOICE_TERMS_NAME),
		flt(frappe.db.get_single_value(SETTINGS, "weed_control_rate_per_square_metre")),
	]
	return all(values)


def make_first_address_service(customer, method=None) -> None:
	"""Desk's new-Customer quick entry makes the first address as Billing; for Evergro it is the garden (spec 046
	Decision 6). ERPNext already ticks it as the Preferred Billing Address."""
	if not (
		customer.flags.is_new_doc and customer.get("address_line1") and customer.customer_primary_address
	):
		return
	if frappe.db.get_value("Address", customer.customer_primary_address, "address_type") == "Billing":
		frappe.db.set_value("Address", customer.customer_primary_address, "address_type", SERVICE)
