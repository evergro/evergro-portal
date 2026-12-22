import mimetypes
import os

import frappe
from frappe import _

from portal.services import (
	amendments,
	billing_day,
	card_prompt,
	customer_notifications,
	home,
	member_offers,
	notifications,
	password,
	payments,
	profile,
	profile_picture,
	properties,
	property_location,
	property_plan,
	push,
	quote_portal,
	referrals,
	route_zones,
	serializers,
	sign_up_payment,
	sign_up_restart,
	support,
	visit_changes,
	visit_hold,
	visits,
	zone_map,
	zone_properties,
)
from portal.services.customer import (
	assert_owns,
	get_customer_for_session,
	get_customers_for_session,
	switch_customer_for_session,
)


@frappe.whitelist()
def get_customers():
	active = get_customer_for_session(allow_unpaid=True)
	return [
		serializers.serialize_customer_account(
			customer=customer,
			customer_name=frappe.db.get_value("Customer", customer, "customer_name"),
			is_active=customer == active,
			is_by_transfer=card_prompt.pays_by_transfer(customer),
		)
		for customer in get_customers_for_session()
	]


@frappe.whitelist(methods=["POST"])
def switch_customer(customer):
	switch_customer_for_session(customer)
	return {"status": "ok"}


@frappe.whitelist()
def get_profile():
	# The page header on the payment pages reads the person's own name and picture, so this one stays open (spec 064)
	return profile.get_profile(get_customer_for_session(allow_unpaid=True))


@frappe.whitelist()
def get_notification_settings(channel: str) -> dict:
	return notifications.get_settings(get_customer_for_session(), channel)


@frappe.whitelist(methods=["POST"])
def save_notification_settings(channel: str, settings: dict) -> dict:
	return notifications.save_settings(get_customer_for_session(), channel, settings)


@frappe.whitelist(methods=["GET"])
def get_notifications() -> dict:
	"""The session user's own notifications, newest first (spec 044)."""
	get_customer_for_session(allow_unpaid=True)
	return customer_notifications.get_list(frappe.session.user)


@frappe.whitelist(methods=["POST"])
def mark_notification_read(notification_id: str) -> dict:
	get_customer_for_session()
	customer_notifications.mark_read(frappe.session.user, notification_id)
	return {"unread": customer_notifications.get_unread_count(frappe.session.user)}


@frappe.whitelist(methods=["POST"])
def mark_all_notifications_read() -> dict:
	get_customer_for_session()
	customer_notifications.mark_all_read(frappe.session.user)
	return {"unread": 0}


@frappe.whitelist(methods=["GET"])
def get_push_status(endpoint: str | None = None) -> dict:
	"""The key a browser subscribes with, and whether this browser is subscribed for the session user."""
	get_customer_for_session()
	return {
		"publicKey": push.get_public_key(),
		"isSubscribed": push.has_subscription(frappe.session.user, endpoint),
	}


@frappe.whitelist(methods=["POST"])
def save_push_subscription(subscription) -> dict:
	"""This browser allows push. The first device also stores the push defaults (spec 044 Decision 9)."""
	customer = get_customer_for_session()
	request = getattr(frappe.local, "request", None)
	push.save_subscription(frappe.session.user, subscription, request and request.headers.get("User-Agent"))
	notifications.get_or_create_row(customer, "Push")
	return {"isSubscribed": True}


@frappe.whitelist(methods=["POST"])
def delete_push_subscription(endpoint: str) -> dict:
	get_customer_for_session()
	push.delete_subscription(frappe.session.user, endpoint)
	return {"isSubscribed": False}


@frappe.whitelist()
def get_home():
	return home.get_home(get_customer_for_session())


@frappe.whitelist(methods=["POST"])
def dismiss_home_guide():
	get_customer_for_session()
	home.dismiss_guide()


@frappe.whitelist(methods=["GET"])
def get_quote(name: str):
	return quote_portal.get_quote(get_customer_for_session(), name)


@frappe.whitelist(methods=["POST"])
def accept_quote(
	name: str,
	accepted_by: str,
	optional_lines=None,
	terms_version: str | None = None,
	payment: str = "deposit",
	choices=None,
):
	lines = frappe.parse_json(optional_lines) or []
	customer = get_customer_for_session()
	return quote_portal.accept(
		customer, name, accepted_by, lines, terms_version, payment, frappe.parse_json(choices) or None
	)


@frappe.whitelist(methods=["POST"])
def pay_quote(name: str):
	return quote_portal.pay(get_customer_for_session(), name)


@frappe.whitelist(methods=["POST"])
def decline_quote(name: str, reason: str, note: str | None = None):
	return quote_portal.decline(get_customer_for_session(), name, reason, note)


@frappe.whitelist(methods=["POST"])
def reopen_quote(name: str):
	return quote_portal.reopen(get_customer_for_session(), name)


@frappe.whitelist(methods=["POST"])
def dismiss_quote_card(name: str):
	quote_portal.dismiss_card(get_customer_for_session(), name)


@frappe.whitelist(methods=["GET"])
def get_member_offer():
	return member_offers.get_member_offer(get_customer_for_session())


@frappe.whitelist(methods=["GET"])
def get_member_offer_preview(campaign: str, property_id: str):
	return member_offers.get_preview(get_customer_for_session(), campaign, property_id)


@frappe.whitelist(methods=["POST"])
def respond_to_member_offer(
	campaign: str, action: str, property_id: str | None = None, day: str | None = None
):
	return member_offers.respond(get_customer_for_session(), campaign, action, property_id, day)


@frappe.whitelist()
def get_schedule_options():
	return visits.get_options(get_customer_for_session())


@frappe.whitelist()
def get_visits(month=None, status=None, service=None, year=None, start=0, page_length=20):
	customer = get_customer_for_session()
	return visits.list_visits(customer, month, status, service, year, start, page_length)


@frappe.whitelist()
def get_visit(visit_id):
	customer = get_customer_for_session()
	assert_owns("Service Visit", visit_id, customer)
	return visits.get_visit(visit_id)


@frappe.whitelist(methods=["POST"])
def skip_visit(visit_id):
	customer = get_customer_for_session()
	assert_owns("Service Visit", visit_id, customer)
	visit_hold.assert_not_held(visit_id)
	visit_changes.skip(visit_id)
	return visits.get_visit(visit_id)


@frappe.whitelist(methods=["POST"])
def request_reschedule(visit_id, date, note=None):
	customer = get_customer_for_session()
	assert_owns("Service Visit", visit_id, customer)
	visit_hold.assert_not_held(visit_id)
	visit_changes.request_reschedule(visit_id, date, note)
	return visits.get_visit(visit_id)


@frappe.whitelist()
def get_private_image(doctype, name=None):
	customer = get_customer_for_session()

	# Only allow images from doctypes we explicitly support.
	if doctype not in {"User", "Address"}:
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	# Someone else's record looks the same as a missing one, so names cannot be guessed
	if doctype == "User":
		if name not in (None, frappe.session.user):
			frappe.throw(_("Not found"), frappe.DoesNotExistError)
		name = frappe.session.user

	doc = frappe.get_doc(doctype, name)

	if doctype == "Address" and not any(
		link.link_doctype == "Customer" and link.link_name == customer for link in doc.links
	):
		frappe.throw(_("Not found"), frappe.DoesNotExistError)

	image_url = doc.get("user_image" if doctype == "User" else "image")

	if not image_url or not image_url.startswith("/private/files/"):
		frappe.throw("Image not found", frappe.DoesNotExistError)

	file_name = frappe.db.get_value(
		"File",
		{
			"file_url": image_url,
			"is_private": 1,
			"attached_to_doctype": doctype,
			"attached_to_name": name,
		},
		"name",
	)

	if not file_name:
		frappe.throw(_("Not found"), frappe.DoesNotExistError)

	file_doc = frappe.get_doc("File", file_name)

	file_path = file_doc.get_full_path()

	if not os.path.isfile(file_path):
		frappe.throw("Image file not found", frappe.DoesNotExistError)

	with open(file_path, "rb") as f:
		content = f.read()

	frappe.local.response.filename = file_doc.file_name
	frappe.local.response.filecontent = content
	frappe.local.response.type = "download"
	# A File has no content type field, so it comes from the file name
	frappe.local.response.content_type = mimetypes.guess_type(file_doc.file_name)[0] or "image/jpeg"


@frappe.whitelist(methods=["POST"])
def update_profile(phone: str, birthday: str | None = None):
	get_customer_for_session()
	profile.update_profile(phone, birthday)
	return {"status": "ok"}


@frappe.whitelist(methods=["POST"])
def upload_profile_picture():
	get_customer_for_session()
	upload = frappe.request.files.get("file")
	if not upload:
		frappe.throw(_("Choose a picture."), profile_picture.InvalidPicture)
	return {"image": profile_picture.save_profile_picture(upload.stream)}


@frappe.whitelist(methods=["POST"])
def update_password(old_password: str, new_password: str):
	get_customer_for_session()
	password.update_password(old_password, new_password)
	return {"status": "ok"}


@frappe.whitelist()
def get_properties():
	return properties.list_properties(get_customer_for_session())


@frappe.whitelist()
def get_property(property_id):
	customer = get_customer_for_session()
	properties.assert_owns_property(property_id, customer)
	return properties.get_property(property_id, customer)


@frappe.whitelist(methods=["POST"])
def update_access_notes(property_id, notes=None):
	customer = get_customer_for_session()
	properties.assert_owns_property(property_id, customer)
	return properties.update_access_notes(property_id, notes, customer)


@frappe.whitelist()
def get_payment_method():
	return payments.get_payment_method(get_customer_for_session(allow_unpaid=True))


@frappe.whitelist()
def get_billing_day():
	return billing_day.get_billing_day_state(get_customer_for_session())


@frappe.whitelist(methods=["POST"])
def update_billing_day(day: int):
	return billing_day.update_billing_day(get_customer_for_session(), day)


@frappe.whitelist()
def get_transactions():
	return payments.list_transactions(get_customer_for_session())


@frappe.whitelist()
def download_invoice(invoice):
	customer = get_customer_for_session()
	payments.send_invoice_pdf(amendments.get_owned_latest_version("Sales Invoice", invoice, customer))


@frappe.whitelist(methods=["POST"])
def start_invoice_payment(invoice):
	customer = get_customer_for_session(allow_unpaid=True)
	return payments.start_invoice_payment(
		amendments.get_owned_latest_version("Sales Invoice", invoice, customer)
	)


@frappe.whitelist(methods=["POST"])
def start_card_update():
	return payments.start_card_update(get_customer_for_session(allow_unpaid=True))


@frappe.whitelist()
def get_finish_sign_up():
	return sign_up_payment.get_finish_sign_up(get_customer_for_session(allow_unpaid=True))


@frappe.whitelist(methods=["POST"])
def restart_sign_up() -> dict:
	sign_up_restart.restart(get_customer_for_session(allow_unpaid=True))
	return {"status": "ok"}


@frappe.whitelist()
def get_support():
	get_customer_for_session()
	return support.get_support()


# POST, because the first read saves the customer's code and Frappe commits only on a POST
@frappe.whitelist(methods=["POST"])
def get_referral() -> dict:
	return referrals.get_referral(get_customer_for_session())


@frappe.whitelist()
def get_map_config() -> dict:
	# Only a customer gets the key, and the key is restricted to the site's domains in Google Cloud
	get_customer_for_session()
	return property_location.get_map_config()


@frappe.whitelist(methods=["GET"])
def get_desk_map_key() -> str:
	return property_location.get_desk_map_key()


@frappe.whitelist(methods=["GET"])
def get_route_zone_outlines() -> list[dict]:
	return route_zones.get_outlines()


@frappe.whitelist(methods=["GET"])
def get_route_zone_pins(zone: str | None = None) -> dict:
	# Staff on the Route Zone form (spec 034); a customer is refused by the role check
	return zone_properties.get_pins(zone)


@frappe.whitelist(methods=["GET"])
def get_zone_map() -> dict:
	# The Map view of Route Zone in Desk (spec 051); a customer is refused by the role check
	return zone_map.get_zone_map()


@frappe.whitelist(methods=["POST"])
def set_property_location(property_id, latitude, longitude, shapes):
	customer = get_customer_for_session()
	properties.assert_owns_property(property_id, customer)
	return property_location.set_location(property_id, latitude, longitude, shapes, customer)


@frappe.whitelist(methods=["POST"])
def start_property_plan(property_id, package, frequency, add_ons=None, start_date=None):
	customer = get_customer_for_session()
	properties.assert_owns_property(property_id, customer)
	add_ons = frappe.parse_json(add_ons) if isinstance(add_ons, str) else add_ons
	return property_plan.start_plan(property_id, customer, package, frequency, add_ons or [], start_date)
