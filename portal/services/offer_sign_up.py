"""A guest with a price signs up from an offer: the customer, the login, the subscription and the terms, in one
transaction (spec 029). Everything about money is worked out again here from the drawing, never taken from the browser."""

import frappe
from frappe import _
from frappe.utils import cint, flt, now_datetime
from frappe.utils.password import update_password

from portal.services import (
	billing_day,
	first_invoice_discount,
	lead_customer,
	lead_party,
	offer_property,
	offer_quote,
	offer_subscription,
	offers,
	once_off_order,
	password,
	profile,
	property_quotation,
	referral_signup,
	route_zones,
	sign_up_lock,
	sign_up_payment,
)

OPEN_DAYS = 5
CARD_PAGE = sign_up_payment.CARD_PAGE
SAVEPOINT = "offer_sign_up"
# One answer for every reason, so the form never tells whether an email or a phone has an account (Decision 3)
NOT_NEW = "We could not create an account with this email. If you already have one, please log in."


class SignUpRefused(frappe.ValidationError):
	pass


def get_open_days(slug: str, pin: dict) -> list[dict]:
	"""The first visit day and the next open days of the pin's zone (Decision 6)."""
	offer_quote.get_running_campaign(slug)
	days = offer_subscription.get_zone_start_dates(get_zone(pin), OPEN_DAYS)
	return [{"date": str(day), "weekday": day.strftime("%A")} for day in days]


def get_zone(pin: dict) -> str:
	if not isinstance(pin, dict):
		frappe.throw(_("Drop your pin on the map first."), SignUpRefused)
	offer_quote.check_service_area(pin.get("lat"), pin.get("lng"))
	zone = route_zones.get_zone_for_point(flt(pin.get("lat")), flt(pin.get("lng")))
	if not zone:
		frappe.throw(_("We do not work in your area yet, so we cannot start a plan there."), SignUpRefused)
	return zone


def start_subscription(slug: str, details: dict, selection: dict) -> dict:
	"""Checks everything first, then makes every record or none. The caller logs the new user in."""
	if frappe.session.user != "Guest":
		frappe.throw(_("You are logged in already. Add another property in the portal."), SignUpRefused)
	if not isinstance(details, dict) or not isinstance(selection, dict):
		frappe.throw(_("We could not read your details."), SignUpRefused)
	person = get_valid_person(details, selection)
	offer_quote.assert_terms_accepted(slug, selection)
	chosen = get_valid_choice(slug, selection)
	chosen["payment"] = sign_up_payment.get_valid_choice(selection.get("payment"))
	assert_new_person(person)
	assert_not_own_referral(selection.get("ref"), person)
	frappe.db.savepoint(SAVEPOINT)
	try:
		result = make_records(slug, person, selection, chosen)
	except Exception:
		frappe.db.rollback(save_point=SAVEPOINT)
		raise
	return result


def get_valid_person(details: dict, selection: dict) -> dict:
	if not cint(details.get("consent")):
		frappe.throw(_("Please tick the box so we may contact you."), SignUpRefused)
	person = referral_signup.get_valid_details(
		{
			**details,
			"city": details.get("city") or "",
			"postal_code": details.get("postal_code") or "",
			"frequency": selection.get("frequency") or "Weekly",
		}
	)
	person["email"] = person["email"].lower()
	person["password"] = details.get("password") or ""
	if not isinstance(person["password"], str):
		frappe.throw(_("Choose a password."), password.WeakPassword)
	password.check_new_password_size(person["password"])
	password.check_strength(person["password"])
	person["birthday"] = profile.get_valid_birthday(details.get("birthday") or None)
	return person


def get_valid_choice(slug: str, selection: dict) -> dict:
	"""The package, add-ons and first day the visitor chose, checked against the price worked out now."""
	zone = get_zone(selection.get("pin"))
	quote = offer_quote.get_selection_quote(slug, selection)
	package = next((row for row in quote["packages"] if row["id"] == selection.get("package")), None)
	if quote["outcome"] != "priced" or not package or package["isQuote"]:
		frappe.throw(
			_("This package needs a quote by hand. Send your details and we will phone you."), SignUpRefused
		)
	return {
		"quote": quote,
		"package": package,
		"addOns": get_valid_add_ons(quote, selection.get("add_ons")),
		"startDate": get_valid_start_date(zone, selection.get("start_date")),
	}


def get_payment_choices(slug: str, selection: dict) -> dict:
	"""The amounts of each way to pay on Start your plan (spec 043), from the lines sign-up would make. The Address is
	not saved yet, so its areas are the ones the server works out of the shapes, as the Address hook does."""
	if not isinstance(selection, dict):
		frappe.throw(_("We could not read your details."), SignUpRefused)
	chosen = get_valid_choice(slug, selection)
	areas = chosen["quote"]["areas"]
	drawing = frappe._dict(
		name=_("your lawn"),
		custom_lawn_area=areas["lawn"],
		custom_paving_area=areas["paving"],
		custom_beds_area=areas["garden beds"],
	)
	package, frequency = chosen["package"], chosen["quote"]["frequency"]
	lines = property_quotation.get_drawing_lines(drawing, package["id"], frequency, chosen["addOns"])
	_rows, once_off = offer_subscription.get_plan_rows(lines)
	offer = get_offer_discounts(slug, chosen, lines, once_off)
	is_free_cut = is_free_cut_only(slug, chosen, once_off)
	percents = first_invoice_discount.get_line_percents(offer["percents"], lines)
	return sign_up_payment.get_choices(lines, once_off, percents, is_free_cut)


DISCOUNT_REWARDS = ("Free first cut", "Discount %", "Fixed price")
DISCOUNT_DEALS = ("Free first cut", "Percent off first month", "Free add-on")


def is_free_cut_only(slug: str, chosen: dict, once_off: list[str]) -> bool:
	"""Whether every first-month discount of this sign-up is a free first cut, so the screen may name it (spec 048)."""
	campaign = offer_quote.get_running_campaign(slug)
	reward = frappe.db.get_value("Campaign", campaign, "custom_reward_type")
	package = chosen["package"]["id"]
	deals = offer_quote.get_kept_deals(chosen["quote"]["deals"], once_off)
	sources = [reward] if reward in DISCOUNT_REWARDS else []
	sources += [
		deal["type"]
		for deal in deals
		if deal["type"] in DISCOUNT_DEALS and deal.get("package") in (None, "", package)
	]
	return bool(sources) and all(source == "Free first cut" for source in sources)


def get_offer_discounts(slug: str, chosen: dict, lines: list[dict], once_off: list[str]) -> dict:
	"""The campaign's reward and the kept deals as first-invoice percents (spec 029 Decision 8)."""
	campaign = offer_quote.get_running_campaign(slug)
	deals = offer_quote.get_kept_deals(chosen["quote"]["deals"], once_off)
	return first_invoice_discount.get_offer_percents(campaign, deals, chosen["package"], lines)


def get_valid_add_ons(quote: dict, chosen) -> list[str]:
	"""The chosen add-ons, each priced in the quote, and every required one whatever the browser sent (spec 048)."""
	priced = {row["id"] for row in quote["addOns"] if row["perMonth"] or row["onceOff"]}
	required = [row["id"] for row in quote["addOns"] if row.get("isRequired") and row["id"] in priced]
	chosen = chosen or []
	if not isinstance(chosen, list) or any(add_on not in priced for add_on in chosen):
		frappe.throw(_("One of your add-ons has no price. Remove it and try again."), SignUpRefused)
	return list(dict.fromkeys(chosen + required))


def get_valid_start_date(zone: str, chosen) -> str:
	days = [str(day) for day in offer_subscription.get_zone_start_dates(zone, OPEN_DAYS)]
	if chosen and chosen not in days:
		frappe.throw(_("Choose one of the first visit days shown."), SignUpRefused)
	return chosen or days[0]


def assert_new_person(person: dict) -> None:
	"""A login, a customer's contact or a converted lead with these details means the person is known: they log in.
	Without this a stranger who knew a customer's phone could join that customer's account."""
	contacts = frappe.get_all("Contact Email", filters={"email_id": person["email"]}, pluck="parent")
	contacts += frappe.get_all("Contact Phone", filters={"phone": person["phone"]}, pluck="parent")
	lead = lead_party.find_lead(person)
	is_known = (
		frappe.db.exists("User", person["email"])
		or frappe.db.exists("User", {"email": person["email"]})
		or frappe.db.exists(
			"Dynamic Link",
			{"parenttype": "Contact", "parent": ["in", contacts or [""]], "link_doctype": "Customer"},
		)
		or (lead and (lead_party.is_converted(lead)))
	)
	if is_known:
		frappe.throw(_(NOT_NEW), SignUpRefused)


def assert_not_own_referral(code, person: dict) -> None:
	"""A customer cannot sign up through their own link (spec 032 Decision 4); the one neutral answer, as for any known
	person."""
	referrer = referral_signup.get_referrer(code)
	if referrer and referral_signup.is_referrer(referrer, person):
		frappe.throw(_(NOT_NEW), SignUpRefused)


def make_records(slug: str, person: dict, selection: dict, chosen: dict) -> dict:
	lead = lead_party.get_or_make_lead(person, offer_quote.LEAD_SOURCE, offers.find_campaign_name(slug))
	address = frappe.get_doc("Address", offer_property.save_property(lead, person, selection))
	offer_quote.add_terms_note(lead, slug, selection)
	note = offer_quote.get_note(slug, person, selection, chosen["quote"], person["birthday"])
	lead_party.add_note(lead, _("Offer: {0}").format(slug), note)
	customer = lead_customer.make_customer_from_lead(address, ignore_permissions=True)
	sign_up_lock.mark_unpaid(customer)
	contact = add_contact_email(customer, person["email"])
	user = make_user(person)
	link_user(customer, contact, user)
	package, frequency = chosen["package"], chosen["quote"]["frequency"]
	lines = property_quotation.get_drawing_lines(address, package["id"], frequency, chosen["addOns"])
	result = offer_subscription.make_subscription(
		customer,
		address.name,
		lines,
		chosen["startDate"],
		ignore_permissions=True,
		interval=sign_up_payment.get_interval(chosen["payment"]),
	)
	referral_signup.add_signed_up_referral(selection.get("ref"), slug, lead, customer, person["name"])
	offer = get_offer_discounts(slug, chosen, lines, result["onceOff"])
	first_invoice_discount.set_offer_discounts(result["subscription"], offer)
	once_off = [line for line in lines if line["item_code"] in result["onceOff"]]
	if once_off:
		once_off_order.make_order(customer, address.name, once_off, chosen["startDate"])
	set_billing_day(customer, chosen["startDate"])
	add_terms_comment(customer, slug)
	# Last, so the first invoice takes the billing day and the offer's discounts (spec 043 Decision 3)
	payment = sign_up_payment.get_payment_result(chosen["payment"], result["subscription"], CARD_PAGE)
	return {
		"user": user,
		"customer": customer,
		"subscription": result["subscription"],
		"onceOff": result["onceOff"],
		"firstVisit": chosen["startDate"],
		"packageName": package["name"],
		"frequency": frequency,
		"perMonth": get_monthly_total(lines, result["onceOff"]),
		"onceOffTotal": get_once_off_total(lines, result["onceOff"]),
		**payment,
	}


def make_user(person: dict) -> str:
	"""A Website User with the Customer role and the visitor's own password. No welcome email: the portal shows the next
	steps (Decision 5). A mobile number on another login stays only on the Contact, since User mobiles are unique."""
	first_name, _separator, last_name = person["name"].partition(" ")
	is_mobile_free = not frappe.db.exists("User", {"mobile_no": person["phone"]})
	user = frappe.get_doc(
		{
			"doctype": "User",
			"email": person["email"],
			"first_name": first_name,
			"last_name": last_name,
			"mobile_no": person["phone"] if is_mobile_free else None,
			"birth_date": person["birthday"],
			"user_type": "Website User",
			"send_welcome_email": 0,
			"roles": [{"role": "Customer"}],
		}
	)
	user.flags.ignore_permissions = True
	user.insert()
	update_password(user.name, person["password"], logout_all_sessions=False)
	return user.name


def add_contact_email(customer: str, email: str):
	"""Before the User is made, so Frappe's own contact for a new User finds this one and makes no second."""
	contact = frappe.get_doc("Contact", frappe.db.get_value("Customer", customer, "customer_primary_contact"))
	if not any(row.email_id == email for row in contact.email_ids):
		contact.append("email_ids", {"email_id": email, "is_primary": not contact.email_ids})
		contact.save(ignore_permissions=True)
	return contact


def link_user(customer: str, contact, user: str) -> None:
	"""The login belongs to the customer (Portal User) and to the customer's contact."""
	doc = frappe.get_doc("Customer", customer)
	doc.append("portal_users", {"user": user})
	doc.save(ignore_permissions=True)
	if not contact.user:
		contact.reload()
		contact.user = user
		contact.save(ignore_permissions=True)


def set_billing_day(customer: str, start_date: str) -> None:
	"""The first visit's day of the month; the 29th to the 31st mean the end of the month (spec 016)."""
	day = frappe.utils.getdate(start_date).day
	day = billing_day.END_OF_MONTH if day > billing_day.LAST_BILLING_DAY else day
	frappe.db.set_value("Customer", customer, billing_day.BILLING_DAY_FIELD, str(day))


def add_terms_comment(customer: str, slug: str) -> None:
	"""The words the customer accepted, on the customer, as the lead's note has them (Decision 11)."""
	terms, version = offer_quote.get_current_terms(slug)
	if not terms:
		return
	content = f"<p><b>{_('Terms accepted: {0}').format(version)}</b></p><p>{now_datetime():%Y-%m-%d %H:%M}</p>{terms}"
	frappe.get_doc("Customer", customer).add_comment("Comment", content)


def get_once_off_total(lines: list[dict], once_off: list[str]) -> float:
	return flt(sum(line["qty"] * line["rate"] for line in lines if line["item_code"] in once_off), 2)


def get_monthly_total(lines: list[dict], once_off: list[str]) -> float:
	return flt(sum(line["qty"] * line["rate"] for line in lines if line["item_code"] not in once_off), 2)
