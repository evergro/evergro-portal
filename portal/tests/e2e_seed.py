"""Demo data for the schedule Playwright tests and screenshots. Never for production.

Run: bench --site evergro.local execute portal.tests.e2e_seed.seed_schedule
For the profile and password tests: bench --site evergro.local execute portal.tests.e2e_seed.seed_profile
For switching customer and the account screenshots: bench --site evergro.local execute portal.tests.e2e_seed.seed_accounts
For the properties tests, after seed_schedule: bench --site evergro.local execute portal.tests.e2e_seed.seed_properties
For the lawn tests, after seed_schedule: bench --site evergro.local execute portal.tests.e2e_seed.seed_lawn
For the payments tests, after seed_schedule: bench --site evergro.local execute portal.tests.e2e_seed.seed_payments
For the referral tests, after seed_schedule: bench --site evergro.local execute portal.tests.e2e_seed.seed_referrals
To give an existing test customer demo visits as well:
bench --site evergro.local execute portal.tests.e2e_seed.seed_customer_visits --kwargs "{'customer': 'Gomolemo'}"
The logins' passwords come from E2E_CUSTOMER_PASSWORD and E2E_OTHER_PASSWORD, so none is stored in the repo.
Running it again deletes the demo visits and makes them afresh, with dates around today.
"""

import io
import json
import math
import os
from urllib.parse import urlsplit

import frappe
from frappe.utils import add_days, add_months, get_first_day, getdate, nowdate
from frappe.utils.password import update_password

from portal.services import lawn_shapes
from portal.tests.utils import make_user
from portal.tests.visit_utils import (
	make_address,
	make_employee,
	make_plan,
	make_service_item,
	make_subscription,
)

CUSTOMER = "E2E Schedule Customer"
PLAN_NAME = "Weekly Lawn Care R800"
OTHER_CUSTOMER = "E2E Other Customer"
SERVICE = "Weekly Lawn Care"
TASKS = ["Mowed lawn", "Edged borders", "Blew paths and driveway"]
PROFILE_CUSTOMER = "E2E Profile Customer"
PROFILE_EMAIL = "e2e-profile@example.com"
PROFILE_DETAILS = {"mobile_no": "0825550177", "birth_date": "1990-05-04", "user_image": None}
MULTI_EMAIL = "e2e-multi@example.com"
MULTI_CUSTOMERS = ("Demo Estate", "Demo Gardens")
NO_CUSTOMER_EMAIL = "e2e-nocustomer@example.com"
SECOND_ADDRESS = {"address_line1": "8 Oxford Road", "address_line2": "Rosebank"}
GARDEN_SERVICE = "Garden Care"
GARDEN_PLAN = "Monthly Garden Care R600"
ACCESS_NOTES = "Gate code 4521. The dog is friendly. Please close the side gate."
DEMO_INVOICE_REMARKS = "E2E demo invoice"
AMENDED_INVOICE_REMARKS = "E2E amended invoice"
# More than the Playwright workers times the spec files that share one demo login
DEMO_SIMULTANEOUS_SESSIONS = 50


def seed_schedule():
	customer = make_demo_customer(CUSTOMER, "e2e-schedule@example.com", "E2E_CUSTOMER_PASSWORD")
	other = make_demo_customer(OTHER_CUSTOMER, "e2e-other@example.com", "E2E_OTHER_PASSWORD")
	plan, crew = make_plan_and_crew()
	delete_visits([customer, other])
	seed_visits(customer, get_subscription(customer, plan), crew)
	seed_visits(other, get_subscription(other, plan), crew[:1], count=1)
	frappe.db.commit()
	return {"customer": customer, "other": other}


def seed_profile():
	"""A login of its own for the profile and password tests, which change its phone and password.

	Running it again puts back the phone, birthday and the password from E2E_PROFILE_PASSWORD."""
	customer = make_demo_customer(PROFILE_CUSTOMER, PROFILE_EMAIL, "E2E_PROFILE_PASSWORD")
	frappe.db.set_value("User", PROFILE_EMAIL, PROFILE_DETAILS)
	return {"customer": customer, "email": PROFILE_EMAIL}


def seed_accounts():
	"""A person with two customers, and a login with no customer, for the switching tests and the screenshots.

	Passwords from E2E_MULTI_PASSWORD and E2E_NOCUSTOMER_PASSWORD."""
	make_user(MULTI_EMAIL, "Alex Demo")
	customers = [make_demo_customer(name, MULTI_EMAIL, "E2E_MULTI_PASSWORD") for name in MULTI_CUSTOMERS]
	make_user(NO_CUSTOMER_EMAIL, "Nora Nobody")
	prepare_demo_login(NO_CUSTOMER_EMAIL, "E2E_NOCUSTOMER_PASSWORD")
	return {"customers": customers, "email": MULTI_EMAIL, "no_customer": NO_CUSTOMER_EMAIL}


def clear_active_customer(user: str = MULTI_EMAIL) -> None:
	"""Forget the person's last chosen customer, so the switching tests start on the first by name."""
	from portal.services.customer import ACTIVE_CUSTOMER_KEY

	frappe.defaults.clear_user_default(ACTIVE_CUSTOMER_KEY, user)
	frappe.db.commit()


def seed_properties():
	"""Two properties for the schedule customer. The first has a photo, access notes and two running plans,
	the second has none of them. Running it again puts back the access notes the tests change."""
	if not frappe.db.exists("Customer", CUSTOMER):
		frappe.throw(f"Run seed_schedule first: {CUSTOMER} does not exist.")
	first = get_address(CUSTOMER)
	second = get_second_address(CUSTOMER)
	frappe.db.set_value("Address", first, "custom_access_notes", ACCESS_NOTES)
	frappe.db.set_value("Address", second, {"custom_access_notes": None, "image": None})
	attach_property_photo(first)
	plan, _crew = make_plan_and_crew()
	frappe.db.set_value("Subscription", get_subscription(CUSTOMER, plan), "custom_service_address", first)
	make_service_item(GARDEN_SERVICE, target_rate=200)
	garden_plan = make_plan(GARDEN_PLAN, GARDEN_SERVICE, monthly_cost=600, visits_per_month=1)
	has_garden_plan = frappe.get_all(
		"Subscription",
		filters=[["party", "=", CUSTOMER], ["Subscription Plan Detail", "plan", "=", garden_plan]],
	)
	if not has_garden_plan:
		make_subscription(CUSTOMER, garden_plan, service_address=first)
	frappe.db.commit()
	return {"customer": CUSTOMER, "properties": [first, second]}


def get_second_address(customer: str) -> str:
	existing = frappe.get_all(
		"Address",
		filters={"address_line1": SECOND_ADDRESS["address_line1"], "address_title": customer},
		pluck="name",
	)
	if existing:
		return existing[0]
	address = make_address(customer, SECOND_ADDRESS["address_line1"])
	frappe.db.set_value("Address", address, "address_line2", SECOND_ADDRESS["address_line2"])
	return address


def attach_property_photo(address: str) -> None:
	if frappe.db.get_value("Address", address, "image"):
		return
	file = frappe.get_doc(
		{
			"doctype": "File",
			"file_name": f"{address}-photo.png",
			"is_private": 1,
			"attached_to_doctype": "Address",
			"attached_to_name": address,
			"attached_to_field": "image",
			"content": make_lawn_png(),
		}
	).insert(ignore_permissions=True)
	frappe.db.set_value("Address", address, "image", file.file_url)


def make_lawn_png() -> bytes:
	"""A freshly mowed lawn: light and dark stripes under a strip of sky. The docs screenshots show it."""
	from PIL import Image, ImageDraw

	image = Image.new("RGB", (900, 500), (64, 142, 70))
	draw = ImageDraw.Draw(image)
	draw.rectangle((0, 0, 900, 110), fill=(176, 214, 232))
	draw.rectangle((0, 90, 900, 130), fill=(38, 96, 52))
	for stripe in range(0, 900, 120):
		draw.polygon(
			[(stripe, 500), (stripe + 60, 500), (stripe + 200, 130), (stripe + 150, 130)], fill=(92, 168, 84)
		)
	buffer = io.BytesIO()
	image.save(buffer, format="PNG")
	return buffer.getvalue()


def seed_payments():
	"""The schedule customer's one Visa card ending 4242, and three invoices: paid, overdue and due.

	Running it again replaces the card. The invoices are made once, because submitted invoices stay in the books,
	and a new due one is added when all are paid."""
	from portal.tests.payment_utils import make_card

	if not frappe.db.exists("Customer", CUSTOMER):
		frappe.throw(f"Run seed_schedule first: {CUSTOMER} does not exist.")
	frappe.db.delete("Paystack Customer Authorization", {"customer": CUSTOMER})
	card = make_card(CUSTOMER, "4242", default=1)
	reset_checkout_address()
	invoices = get_demo_invoices()
	frappe.db.commit()
	return {"customer": CUSTOMER, "card": card, "invoices": invoices}


def seed_amended_invoice():
	"""An unpaid invoice of the demo customer that was cancelled and amended with a 10% late fee (spec 053).

	Made once. Returns the old and the amended name, so the checkout test can open the old one."""
	from frappe_paystack.utils.late_fee_amendment import amend_with_late_fee

	from portal.services.amendments import get_latest_version
	from portal.tests.payment_utils import make_invoice

	filters = {"customer": CUSTOMER, "remarks": AMENDED_INVOICE_REMARKS, "amended_from": ["is", "not set"]}
	old = frappe.db.get_value("Sales Invoice", filters, "name")
	if not old:
		# Completely unpaid: no card check credit is taken off it, and it is posted today, after any credit the
		# customer holds, which would otherwise count as money on it
		old = make_invoice(CUSTOMER, 800, remarks=AMENDED_INVOICE_REMARKS, allocate_advances=0)
		amend_with_late_fee(frappe.get_doc("Sales Invoice", old), 10)
	frappe.db.commit()
	return {"old": old, "amended": get_latest_version("Sales Invoice", old)}


def reset_checkout_address() -> None:
	"""The checkout edits the newest Billing address. Both demo addresses are Billing, and the home tests touch both,
	so the first one (no suburb) is put back, which also makes it the newest: the edit test then knows what it changes."""
	first = get_address(CUSTOMER)
	frappe.db.set_value(
		"Address",
		first,
		{
			"address_line1": "24 Jacaranda Lane",
			"address_line2": None,
			"city": "Johannesburg",
			"pincode": None,
		},
	)


def get_demo_invoices() -> list[str]:
	from portal.tests.payment_utils import make_invoice, pay_invoice

	existing = frappe.get_all(
		"Sales Invoice",
		filters={"customer": CUSTOMER, "remarks": DEMO_INVOICE_REMARKS, "docstatus": 1},
		fields=["name", "outstanding_amount"],
	)
	if existing:
		# A hand check may have paid them all: the checkout tests need one unpaid invoice
		if all(row.outstanding_amount <= 0 for row in existing):
			existing.append(frappe._dict(name=make_invoice(CUSTOMER, 800, remarks=DEMO_INVOICE_REMARKS)))
		return [row.name for row in existing]
	paid = make_invoice(CUSTOMER, 800, days_ago=40, remarks=DEMO_INVOICE_REMARKS)
	pay_invoice(paid)
	overdue = make_invoice(CUSTOMER, 800, days_ago=20, remarks=DEMO_INVOICE_REMARKS)
	due = make_invoice(CUSTOMER, 800, days_ago=0, remarks=DEMO_INVOICE_REMARKS)
	return [paid, overdue, due]


def prepare_demo_login(email: str, password_variable: str) -> None:
	"""The password from the environment, and room for the Playwright tests that log in as this person in parallel.

	Frappe logs out the oldest sessions past the User's simultaneous_sessions (2 by default), which broke tests
	running at the same time."""
	password = os.environ.get(password_variable)
	if password:
		update_password(email, password)
	frappe.db.set_value("User", email, "simultaneous_sessions", DEMO_SIMULTANEOUS_SESSIONS)


def seed_customer_visits(customer: str):
	"""Demo visits for an existing test customer, on a demo subscription that is cancelled at once so it never invoices.

	Running it again replaces only the visits on that demo subscription. The customer's other records stay."""
	if not get_address(customer):
		frappe.throw(f"Customer {customer} has no address. Add one first.")
	plan, crew = make_plan_and_crew()
	subscription = get_demo_subscription(customer, plan)
	names = frappe.get_all(
		"Service Visit", {"customer": customer, "subscription": subscription}, pluck="name"
	)
	delete_visit_names(names)
	seed_visits(customer, subscription, crew)
	frappe.db.commit()
	return {"customer": customer, "subscription": subscription}


def make_plan_and_crew() -> tuple[str, list[str]]:
	make_service_item(SERVICE, target_rate=200)
	plan = make_plan(PLAN_NAME, SERVICE, monthly_cost=800, visits_per_month=4)
	return plan, [make_employee("Sipho"), make_employee("Thabo")]


def get_demo_subscription(customer: str, plan: str) -> str:
	detail = frappe.qb.DocType("Subscription Plan Detail")
	subscription = frappe.qb.DocType("Subscription")
	existing = (
		frappe.qb.from_(detail)
		.join(subscription)
		.on(detail.parent == subscription.name)
		.select(subscription.name)
		.where((detail.plan == plan) & (subscription.party == customer))
	).run(pluck="name")
	if existing:
		return existing[0]
	name = make_subscription(customer, plan)
	# Cancelled so it never invoices
	frappe.get_doc("Subscription", name).cancel_subscription()
	return name


def delete_visits(customers: list[str]):
	delete_visit_names(frappe.get_all("Service Visit", {"customer": ["in", customers]}, pluck="name"))


def delete_visit_names(names: list[str]):
	if not names:
		return
	for child in ("Service Visit Task", "Service Visit Crew Member"):
		frappe.db.delete(child, {"parent": ["in", names]})
	files = frappe.get_all(
		"File", {"attached_to_doctype": "Service Visit", "attached_to_name": ["in", names]}
	)
	for file in files:
		frappe.delete_doc("File", file.name, force=True, ignore_permissions=True)
	frappe.db.delete("Service Visit", {"name": ["in", names]})


def make_demo_customer(customer_name: str, email: str, password_variable: str) -> str:
	make_user(email, f"{customer_name.split()[1]} Tester")
	prepare_demo_login(email, password_variable)
	if not frappe.db.exists("Customer", customer_name):
		customer = frappe.get_doc(
			{
				"doctype": "Customer",
				"customer_name": customer_name,
				"customer_type": "Individual",
				"customer_group": frappe.db.get_value("Customer Group", {"is_group": 0}),
				"territory": frappe.db.get_value("Territory", {"is_group": 0}),
				"portal_users": [{"user": email}],
			}
		)
		customer.insert(ignore_permissions=True)
		make_address(customer.name)
	return customer_name


def get_address(customer: str) -> str:
	"""The customer's first address. The schedule customer has a second one (seed_properties) that visits do not use."""
	return frappe.db.get_value(
		"Dynamic Link", {"link_name": customer, "parenttype": "Address"}, "parent", order_by="creation asc"
	)


def get_subscription(customer: str, plan: str) -> str:
	# The oldest, because seed_properties gives the schedule customer a second plan that visits do not use
	existing = frappe.db.get_value("Subscription", {"party": customer}, "name", order_by="creation asc")
	return existing or make_subscription(customer, plan)


def seed_visits(customer: str, subscription: str, crew: list[str], count: int = 20):
	address = get_address(customer)
	today = getdate(nowdate())
	first = get_first_day(add_months(today, -3))
	dates = [add_days(first, 7 * week + 2) for week in range(count)]
	visits = [make_seeded_visit(customer, address, subscription, crew, visit_date) for visit_date in dates]
	past = [visit for visit in visits if getdate(visit.scheduled_date) < today]
	if len(past) >= 3:
		mark_skipped(past[1])
		mark_rescheduled(past[-2], visits[-1])
	for visit in visits:
		if visit.status == "Completed":
			attach_photos(visit)


def make_seeded_visit(customer, address, subscription, crew, visit_date):
	is_past = getdate(visit_date) < getdate(nowdate())
	visit = frappe.get_doc(
		{
			"doctype": "Service Visit",
			"customer": customer,
			"address": address,
			"subscription": subscription,
			"scheduled_date": visit_date,
			"window_start": "09:00",
			"window_end": "11:00",
			"crew": [{"employee": employee} for employee in crew],
		}
	)
	if is_past:
		visit.update(completed_values())
	visit.insert(ignore_permissions=True)
	return visit


def completed_values() -> dict:
	return {
		"status": "Completed",
		"arrival_time": "09:10",
		"finish_time": "10:05",
		"summary": "Mowed and edged the lawn and cleared the garden waste.",
		"notes": "The lawn is looking healthy. Feed it again next month.",
		"team_note": "Gate latched after service",
		"tasks": [{"task": task} for task in TASKS],
	}


# A visit that did not happen has no times, tasks or photos
NOT_DONE = {
	"arrival_time": None,
	"finish_time": None,
	"tasks": [],
	"summary": None,
	"notes": None,
	"team_note": None,
}


def mark_skipped(visit):
	visit.update({"status": "Skipped", "reason": "The gate was locked when the team arrived."})
	visit.update(NOT_DONE)
	visit.save(ignore_permissions=True)


def mark_rescheduled(visit, new_visit):
	visit.update(
		{"status": "Rescheduled", "reason": "Heavy rain was forecast.", "rescheduled_to": new_visit.name}
	)
	visit.update(NOT_DONE)
	visit.save(ignore_permissions=True)


def attach_photos(visit):
	for fieldname, colour in (("before_photo", (161, 128, 72)), ("after_photo", (52, 140, 64))):
		file = frappe.get_doc(
			{
				"doctype": "File",
				"file_name": f"{visit.name}-{fieldname}.png",
				"is_private": 1,
				"attached_to_doctype": "Service Visit",
				"attached_to_name": visit.name,
				"attached_to_field": fieldname,
				"content": make_png(colour, visit.name),
			}
		).insert(ignore_permissions=True)
		visit.db_set(fieldname, file.file_url)


def make_png(colour: tuple[int, int, int], label: str) -> bytes:
	from PIL import Image, ImageDraw

	# Frappe reuses a File with the same content, so each image carries its visit's name
	image = Image.new("RGB", (480, 320), colour)
	ImageDraw.Draw(image).text((16, 16), label, fill=(255, 255, 255))
	buffer = io.BytesIO()
	image.save(buffer, format="PNG")
	return buffer.getvalue()


def set_billing_day(day: str = "", customer: str = "") -> None:
	"""What an agent does in Desk: set or clear the Billing day of a demo customer (the schedule customer by default)."""
	frappe.db.set_value(
		"Customer",
		customer or CUSTOMER,
		{"custom_billing_day": day or None, "custom_billing_day_changed_on": None},
	)
	frappe.db.commit()


def give_card_and_clear_billing_day(customer: str = OTHER_CUSTOMER) -> None:
	"""A customer who may choose a payment date: one saved card, no day set, no earlier change and no invoice.

	An overdue invoice blocks the change, so a hand check's subscription and its invoices are removed first."""
	from portal.tests.payment_utils import make_card

	for subscription in frappe.get_all(
		"Subscription", {"party": customer, "status": ["!=", "Cancelled"]}, pluck="name"
	):
		frappe.get_doc("Subscription", subscription).cancel_subscription()
	delete_customer_money(customer)
	frappe.db.delete("Paystack Customer Authorization", {"customer": customer})
	make_card(customer, "1111", default=1)
	set_billing_day("", customer)


def set_support_numbers(phone: str = "082 925 4447", whatsapp: str = "27829254447") -> None:
	"""What staff do in Desk: fill the phone and WhatsApp numbers on the default company."""
	company = frappe.db.get_single_value("Global Defaults", "default_company")
	frappe.db.set_value("Company", company, {"phone_no": phone, "custom_whatsapp": whatsapp})
	frappe.db.commit()


def clear_notification_settings(customer: str = "") -> None:
	"""A customer who has never opened Notifications: no rows, so the defaults apply."""
	frappe.db.delete("Customer Notification Setting", {"customer": customer or CUSTOMER})
	frappe.db.commit()


def make_new_member(customer: str = "") -> None:
	"""A demo customer made today who has set up nothing: no saved choice, access notes or card."""
	customer = customer or CUSTOMER
	frappe.db.delete("Customer Notification Setting", {"customer": customer})
	frappe.db.delete("Paystack Customer Authorization", {"customer": customer})
	linked = frappe.get_all(
		"Dynamic Link",
		filters={"parenttype": "Address", "link_doctype": "Customer", "link_name": customer},
		pluck="parent",
	)
	for address in linked:
		frappe.db.set_value("Address", address, "custom_access_notes", "")
	frappe.db.set_value("Customer", customer, "creation", frappe.utils.now())
	frappe.db.delete("DefaultValue", {"defkey": "portal_home_guide_dismissed"})
	frappe.clear_cache()
	frappe.db.commit()


def make_old_member(customer: str = "") -> None:
	frappe.db.set_value(
		"Customer", customer or CUSTOMER, "creation", frappe.utils.add_days(frappe.utils.now(), -60)
	)
	frappe.db.commit()


def seed_referrals(customer: str = "") -> None:
	"""Three referred friends for a demo customer: one active (has paid), one paused (paid once, now overdue) and one who has not started."""
	from portal.tests.payment_utils import make_invoice, pay_invoice
	from portal.tests.utils import make_customer_with_login

	customer = customer or CUSTOMER
	frappe.db.delete("Customer Referral", {"referrer": customer})
	service = make_service_item(SERVICE)
	# The demo plan is a standard visit, so it sits in the referral group staff set (spec 032 Decision 7)
	group = frappe.db.get_single_value("Evergro Portal Settings", "referral_item_group")
	if group:
		frappe.db.set_value("Item", service, "item_group", group)
	plan = make_plan(PLAN_NAME, service, 800)
	friends = {}
	for label, status in (("Active", "Active"), ("Paused", "Paused"), ("Pending", "Pending")):
		email = f"e2e-friend-{label.lower()}@example.com"
		friends[status] = make_customer_with_login(email, f"E2E Friend {label}")
		frappe.db.set_value("Customer", friends[status], "custom_referral_code", None)
	for status in ("Active", "Paused"):
		if not frappe.db.exists("Subscription", {"party": friends[status]}):
			make_subscription(friends[status], plan)
	# Active and Paused friends have paid an invoice. The paused one has a later invoice that is overdue
	for status in ("Active", "Paused"):
		if not frappe.db.exists(
			"Sales Invoice", {"customer": friends[status], "docstatus": 1, "status": "Paid"}
		):
			pay_invoice(make_invoice(friends[status], days_ago=60, due_in=7))
	if not frappe.db.exists(
		"Sales Invoice", {"customer": friends["Paused"], "docstatus": 1, "status": "Overdue"}
	):
		make_invoice(friends["Paused"], days_ago=30, due_in=7)
	for status, friend in friends.items():
		frappe.get_doc(
			{
				"doctype": "Customer Referral",
				"referrer": customer,
				"referred_name": f"E2E Friend {status}",
				"referred_customer": friend if status != "Pending" else None,
			}
		).insert(ignore_permissions=True)
	frappe.db.commit()


def seed_lawn(customer: str = "") -> None:
	"""A band for 100 to 150 m² (no prices) and a 120 m² lawn on the demo customer's first property."""
	customer = customer or CUSTOMER
	if not frappe.db.exists("Lawn Area Band", "100 to 150 m²"):
		frappe.get_doc(
			{"doctype": "Lawn Area Band", "band_label": "100 to 150 m²", "from_area": 100, "to_area": 150}
		).insert()
	address = frappe.db.get_value(
		"Dynamic Link",
		{"parenttype": "Address", "link_doctype": "Customer", "link_name": customer},
		"parent",
		order_by="creation asc",
	)
	# Unlocked first: the verified lock refuses a new drawing in the same save that unticks it
	frappe.db.set_value("Address", address, "custom_lawn_verified", 0)
	doc = frappe.get_doc("Address", address)
	# A lawn of about 120 m² around the pin: 12 m by 10 m
	north, east = 0.000108, 0.000100
	outline = [
		{"lat": -26.1076 + sign_lat * north / 2, "lng": 28.0567 + sign_lng * east / 2}
		for sign_lat, sign_lng in ((1, -1), (1, 1), (-1, 1), (-1, -1))
	]
	doc.update(
		{
			"custom_latitude": -26.1076,
			"custom_longitude": 28.0567,
			"custom_lawn_shapes": json.dumps([{"type": "grass", "path": outline}]),
			"custom_lawn_verified": 0,
		}
	)
	doc.save()
	frappe.db.commit()


# A public park (Zoo Lake, Johannesburg), never a home: the measuring screenshots are published
DEMO_PARK = (-26.15712, 28.03110)


def seed_measure_demo(
	verified: int = 0, latitude: float = DEMO_PARK[0], longitude: float = DEMO_PARK[1], shapes: str = ""
) -> None:
	"""The demo property with two grass shapes and a paving shape, for the measuring screenshots (spec 019, phase 4).
	`shapes` is a JSON list of [type, north, east, height, width] in metres from the pin; empty draws nothing."""
	address = get_demo_address()
	# Unlocked first, as in seed_lawn: a verified drawing cannot change in a save
	frappe.db.set_value("Address", address, "custom_lawn_verified", 0)
	doc = frappe.get_doc("Address", address)
	doc.custom_latitude, doc.custom_longitude = latitude, longitude
	doc.custom_lawn_shapes = (
		json.dumps([make_rectangle(latitude, longitude, *row) for row in json.loads(shapes)])
		if shapes
		else None
	)
	if not shapes:
		doc.custom_lawn_area = doc.custom_paving_area = 0
	doc.custom_lawn_verified = verified
	doc.save()
	frappe.db.commit()


def make_rectangle(latitude, longitude, kind, north, east, height, width) -> dict:
	to_lat, to_lng = 1 / 111320, 1 / (111320 * math.cos(math.radians(latitude)))
	south, west = latitude + north * to_lat, longitude + east * to_lng
	north_edge, east_edge = south + height * to_lat, west + width * to_lng
	return {
		"type": kind,
		"path": [
			{"lat": south, "lng": west},
			{"lat": north_edge, "lng": west},
			{"lat": north_edge, "lng": east_edge},
			{"lat": south, "lng": east_edge},
		],
	}


MAP_ADDRESS_TITLES = {1: "E2E Verified Lawn", 0: "E2E Unverified Lawn"}


def seed_verified_address() -> str:
	"""A verified Address with a drawing, for the read-only map in Desk (spec 030). Returns its name."""
	return make_map_address(verified=1)


def seed_map_addresses() -> dict:
	"""A verified and an unverified Address with a drawing, for the every-map search test (spec 030)."""
	return {"verified": make_map_address(verified=1), "unverified": make_map_address(verified=0)}


def make_map_address(verified: int) -> str:
	"""An Address at the demo park with grass and paving, linked to no customer, so no portal test sees it."""
	title = MAP_ADDRESS_TITLES[verified]
	name = frappe.db.get_value("Address", {"address_title": title})
	if not name:
		name = (
			frappe.get_doc(
				{
					"doctype": "Address",
					"address_title": title,
					"address_type": "Other",
					"address_line1": "Zoo Lake Park",
					"city": "Johannesburg",
					"country": "South Africa",
				}
			)
			.insert(ignore_permissions=True)
			.name
		)
	latitude, longitude = DEMO_PARK
	shapes = [
		make_rectangle(latitude, longitude, *row)
		for row in (("grass", -6, -8, 12, 10), ("paving", -6, 4, 6, 5))
	]
	totals = lawn_shapes.get_totals(shapes)
	# Straight to the database: the verified lock refuses a changed drawing on save, which is what the test checks
	frappe.db.set_value(
		"Address",
		name,
		{
			"custom_latitude": latitude,
			"custom_longitude": longitude,
			"custom_lawn_shapes": json.dumps(shapes),
			"custom_lawn_area": totals["grass"],
			"custom_paving_area": totals["paving"],
			"custom_lawn_verified": verified,
		},
	)
	frappe.db.commit()
	return name


# The worked example of spec 025 at the demo park: 700 m² of lawn, 150 m² of paving and 80 m² of beds
PRICE_DEMO_SHAPES = (("grass", -14, -20, 25, 28), ("paving", 12, -20, 10, 15), ("beds", 12, -4, 8, 10))


def seed_property_price(verified: int = 1) -> str:
	"""The demo customer's second property (no plan) drawn at the park inside the Demo Tuesday zone, for Your price,
	Make quotation and Start this plan (spec 028). Its subscriptions from an earlier run are deleted. Returns it."""
	address = get_second_address(CUSTOMER)
	# The page test checks a fortnightly price, which depends on this setting; a hand check may have left it at 0
	frappe.db.set_single_value("Evergro Portal Settings", "fortnightly_uplift_percent", 30)
	for subscription in frappe.get_all("Subscription", {"custom_service_address": address}, pluck="name"):
		frappe.db.delete("Service Visit", {"subscription": subscription})
		frappe.delete_doc("Subscription", subscription, force=True)
	latitude, longitude = DEMO_PARK
	shapes = [make_rectangle(latitude, longitude, *row) for row in PRICE_DEMO_SHAPES]
	totals = lawn_shapes.get_totals(shapes)
	frappe.db.set_value(
		"Address",
		address,
		{
			"custom_latitude": latitude,
			"custom_longitude": longitude,
			"custom_lawn_shapes": json.dumps(shapes),
			"custom_lawn_area": totals["grass"],
			"custom_paving_area": totals["paving"],
			"custom_beds_area": totals["beds"],
			"custom_lawn_verified": verified,
			"custom_route_zone": "Demo Tuesday zone"
			if frappe.db.exists("Route Zone", "Demo Tuesday zone")
			else None,
		},
	)
	frappe.db.commit()
	return address


def clear_property_price() -> None:
	"""The second property back to no drawing and no plan, as the properties tests expect it."""
	address = seed_property_price(verified=0)
	frappe.db.set_value(
		"Address",
		address,
		{
			"custom_lawn_shapes": None,
			"custom_lawn_area": 0,
			"custom_paving_area": 0,
			"custom_beds_area": 0,
			"custom_latitude": 0,
			"custom_longitude": 0,
			"custom_route_zone": None,
		},
	)
	frappe.db.commit()


def set_plan_card(consent: int = 1) -> None:
	"""The demo customer's saved card, with or without consent to charge it monthly, for Start this plan (spec 028)."""
	from portal.tests.payment_utils import make_card

	if not frappe.db.exists("Paystack Customer Authorization", {"customer": CUSTOMER, "active": 1}):
		make_card(CUSTOMER, "4242", default=1)
	frappe.db.set_value(
		"Paystack Customer Authorization", {"customer": CUSTOMER, "active": 1}, "recurring_consent", consent
	)
	frappe.db.commit()


# Two small zones in Bloemfontein, far from every demo pin, so no offer or property test lands in them (spec 030)
MAP_ZONES = (
	("E2E map zone A", "Tuesday", -29.1200, 0.0025),
	("E2E map zone B", "Thursday", -29.1225, 0.0004),
)


def seed_zone_map() -> list[str]:
	"""Two neighbouring active zones for the zone map test. Safe to run again: it resets their boundaries."""
	names = []
	for name, weekday, north, height in MAP_ZONES:
		boundary = [
			{"lat": north, "lng": 26.2100},
			{"lat": north, "lng": 26.2130},
			{"lat": north - height, "lng": 26.2130},
			{"lat": north - height, "lng": 26.2100},
		]
		if not frappe.db.exists("Route Zone", name):
			frappe.get_doc({"doctype": "Route Zone", "zone_name": name, "weekday": weekday}).insert()
		frappe.db.set_value(
			"Route Zone", name, {"boundary": json.dumps(boundary), "is_active": 1, "weekday": weekday}
		)
		names.append(name)
	frappe.db.commit()
	return names


def get_demo_address(customer: str = "") -> str:
	return frappe.db.get_value(
		"Dynamic Link",
		{"parenttype": "Address", "link_doctype": "Customer", "link_name": customer or CUSTOMER},
		"parent",
		order_by="creation asc",
	)


def clear_lawn(customer: str = "") -> None:
	"""A property with no pin and no lawn."""
	for address in frappe.get_all(
		"Dynamic Link",
		{"parenttype": "Address", "link_doctype": "Customer", "link_name": customer or CUSTOMER},
		pluck="parent",
	):
		frappe.db.set_value(
			"Address",
			address,
			{
				"custom_latitude": 0,
				"custom_longitude": 0,
				"custom_lawn_area": 0,
				"custom_paving_area": 0,
				"custom_area_band": None,
				"custom_lawn_shapes": None,
				"custom_lawn_verified": 0,
			},
		)
	frappe.db.commit()


def get_referral_code() -> str:
	"""Playwright's offer-referral test: the demo customer's code, after the referral offer is seeded (spec 032)."""
	from portal.services import referral_signup, referrals

	referral_signup.seed_referral_campaign()
	frappe.db.commit()
	return referrals.get_or_create_code(CUSTOMER)


def make_referrer_session() -> str:
	"""A session for the demo customer's login, which has no password on this machine; `end_referrer_sessions` removes it."""
	return make_login_session(frappe.db.get_value("Portal User", {"parent": CUSTOMER}, "user"))


def make_login_session(user: str) -> str:
	from frappe.auth import CookieManager
	from frappe.sessions import Session
	from werkzeug.test import EnvironBuilder
	from werkzeug.wrappers import Request

	frappe.local.request = Request(EnvironBuilder().get_environ())
	frappe.local.request_ip = "127.0.0.1"
	frappe.local.cookie_manager = CookieManager()
	session = Session(user, resume=False, full_name="", user_type="Website User")
	frappe.db.commit()
	return session.sid


def end_referrer_sessions() -> None:
	frappe.db.delete("Sessions", {"user": frappe.db.get_value("Portal User", {"parent": CUSTOMER}, "user")})
	frappe.db.commit()


def get_signed_up_referral() -> str:
	"""The status of the demo customer's newest referral made by an e2e sign-up, and whether it names the friend."""
	row = frappe.db.get_value(
		"Customer Referral",
		{"referrer": CUSTOMER, "referred_customer": ["is", "set"], "lead": ["is", "set"]},
		["status", "campaign"],
		as_dict=True,
		order_by="creation desc",
	)
	return f"{row.status} {row.campaign}" if row else "missing"


def seed_owner_review_screens() -> None:
	"""Demo records for the Desk screenshots: a second band with prices, a quote follow-up ToDo and a referrer named Lindiwe."""
	from frappe.utils import add_days, nowdate

	from portal.services import quote_follow_up, referrals
	from portal.tests.test_quote_follow_up import make_item
	from portal.tests.utils import make_customer_with_login

	if not frappe.db.exists("Lawn Area Band", "150 to 200 m²"):
		frappe.get_doc(
			{
				"doctype": "Lawn Area Band",
				"band_label": "150 to 200 m²",
				"from_area": 150,
				"to_area": 200,
				"plans": [
					{"frequency": "Weekly", "plan": "Weekly Lawn Care R800"},
					{"frequency": "Fortnightly", "plan": "Monthly Garden Care R600"},
				],
			}
		).insert()
	quotation = frappe.get_doc(
		{
			"doctype": "Quotation",
			"quotation_to": "Customer",
			"party_name": CUSTOMER,
			"company": frappe.db.get_single_value("Global Defaults", "default_company"),
			"transaction_date": add_days(nowdate(), -3),
			"valid_till": add_days(nowdate(), 30),
			"items": [{"item_code": make_item(), "qty": 1, "rate": 450}],
		}
	).insert(ignore_permissions=True)
	quotation.submit()
	quote_follow_up.add_todo(quotation, 3, "e2e-staff@example.com")
	frappe.db.set_single_value("Evergro Portal Settings", "quote_follow_up_agent", "e2e-staff@example.com")
	make_customer_with_login("demo-referrer@example.com", "Lindiwe Demo")
	print(referrals.get_or_create_code("Lindiwe Demo"))
	frappe.db.commit()


def clear_owner_review_screens() -> None:
	"""Remove what `seed_owner_review_screens` made."""
	from frappe.utils import add_days, nowdate

	frappe.db.set_single_value("Evergro Portal Settings", "quote_follow_up_agent", None)
	for todo in frappe.get_all(
		"ToDo", {"reference_type": "Quotation", "allocated_to": "e2e-staff@example.com"}, pluck="name"
	):
		frappe.delete_doc("ToDo", todo, force=True)
	for quotation in frappe.get_all(
		"Quotation",
		{"party_name": CUSTOMER, "docstatus": 1, "transaction_date": add_days(nowdate(), -3)},
		pluck="name",
	):
		doc = frappe.get_doc("Quotation", quotation)
		doc.cancel()
		frappe.delete_doc("Quotation", quotation, force=True)
	frappe.delete_doc("Lawn Area Band", "150 to 200 m²", force=True, ignore_missing=True)
	frappe.db.commit()


def seed_route_zone() -> None:
	"""A Tuesday zone around the demo property's pin, and its first subscription ticked (spec 021 screenshots).

	No visits are made: the demo customer's hand-made visits are what the Schedule tests read."""
	latitude, longitude = DEMO_PARK
	boundary = [
		{"lat": latitude + north, "lng": longitude + east}
		for north, east in ((0.006, -0.008), (0.006, 0.009), (-0.005, 0.01), (-0.007, -0.006))
	]
	if not frappe.db.exists("Route Zone", "Demo Tuesday zone"):
		frappe.get_doc(
			{
				"doctype": "Route Zone",
				"zone_name": "Demo Tuesday zone",
				"weekday": "Tuesday",
				"capacity_per_day": 8,
			}
		).insert()
	zone = frappe.get_doc("Route Zone", "Demo Tuesday zone")
	zone.boundary = json.dumps(boundary)
	zone.save()
	address = frappe.get_doc("Address", get_demo_address())
	address.custom_route_zone = None
	address.save()
	frappe.db.set_value("Subscription", get_zone_demo_subscription(), "custom_create_service_visits", 1)
	frappe.db.commit()


def clear_route_zone() -> None:
	"""Undoes seed_route_zone, so the daily job makes no visits for the demo customer."""
	frappe.db.set_value("Subscription", get_zone_demo_subscription(), "custom_create_service_visits", 0)
	frappe.db.set_value("Address", get_demo_address(), "custom_route_zone", None)
	frappe.db.commit()


def get_zone_demo_subscription() -> str:
	return frappe.get_all(
		"Subscription",
		{"party": CUSTOMER, "custom_service_address": get_demo_address()},
		pluck="name",
		order_by="name",
	)[0]


def seed_offer():
	"""A running Campaign offer at /offer/e2e-offer (spec 024). Safe to run twice."""
	values = {
		"custom_slug": "e2e-offer",
		"custom_headline": "Your first cut is on us",
		"custom_offer_text": "Sign up before the end of the month.",
		"custom_reward_type": "Discount %",
		"custom_reward_value": 15,
		"custom_terms": "<h3>Who this is for</h3><p>Terms for the e2e offer.</p>",
		"custom_start_date": None,
		"custom_end_date": add_days(nowdate(), 30),
	}
	name = frappe.db.get_value("Campaign", {"custom_slug": "e2e-offer"})
	doc = frappe.get_doc("Campaign", name) if name else frappe.new_doc("Campaign")
	doc.update({"campaign_name": "E2E offer", "naming_series": "SAL-CAM-.YYYY.-", **values})
	doc.save(ignore_permissions=True)
	frappe.db.commit()


def seed_hero_offer():
	"""A second running offer with a hero image, and the standard page (spec 025). Safe to run twice."""
	from portal.services import offer_catalogue

	seed_offer()
	offer_catalogue.seed_standard_prices()
	name = frappe.db.get_value("Campaign", {"custom_slug": "e2e-hero-offer"})
	doc = frappe.get_doc("Campaign", name) if name else frappe.new_doc("Campaign")
	doc.update(
		{
			"campaign_name": "E2E hero offer",
			"naming_series": "SAL-CAM-.YYYY.-",
			"custom_slug": "e2e-hero-offer",
			"custom_headline": "Your first cut is on us",
			"custom_offer_text": "Sign up before the end of the month.",
			"custom_reward_type": "Discount %",
			"custom_reward_value": 15,
			"custom_hero_image": "/files/e2e-hero.jpg",
			"custom_terms": "<h3>Who this is for</h3><p>Terms for the hero offer.</p>",
		}
	)
	doc.save(ignore_permissions=True)
	seed_members_offer()
	frappe.db.commit()


def seed_members_offer():
	"""A running offer for existing clients, which a guest sees only as Log in (spec 025)."""
	name = frappe.db.get_value("Campaign", {"custom_slug": "e2e-members-offer"})
	doc = frappe.get_doc("Campaign", name) if name else frappe.new_doc("Campaign")
	doc.update(
		{
			"campaign_name": "E2E members offer",
			"naming_series": "SAL-CAM-.YYYY.-",
			"custom_slug": "e2e-members-offer",
			"custom_audience": "Existing clients",
			"custom_headline": "For our customers",
		}
	)
	doc.save(ignore_permissions=True)


def seed_offer_flow():
	"""The e2e-offer campaign with questions, the notes' rates and a Route Zone round -26.205, 28.005 (spec 025)."""
	from portal.services import offer_catalogue
	from portal.tests.test_route_zones import SQUARE

	seed_offer()
	offer_catalogue.seed()
	if not frappe.db.exists("Route Zone", "E2E offer zone"):
		frappe.get_doc(
			{
				"doctype": "Route Zone",
				"zone_name": "E2E offer zone",
				"weekday": "Tuesday",
				"is_active": 1,
				"boundary": json.dumps(SQUARE),
			}
		).insert(ignore_permissions=True)
	campaign = frappe.get_doc("Campaign", frappe.db.get_value("Campaign", {"custom_slug": "e2e-offer"}))
	if not campaign.custom_questions:
		for key, question, answers in (
			(
				"goal",
				"What do you want most?",
				[("tidy", "Suggest package", "PKG-ESSENTIAL"), ("green", "Suggest package", "PKG-PREMIUM")],
			),
			(
				"dog",
				"Do you have a dog?",
				[("yes", "Add add-on", "SRV-POOP-SCOOP-ADDON"), ("no", "Nothing", "")],
			),
		):
			for answer, effect, value in answers:
				campaign.append(
					"custom_questions",
					{
						"question_key": key,
						"question": question,
						"answer_key": answer,
						"answer_label": answer.title(),
						"effect": effect,
						"effect_value": value,
					},
				)
		campaign.save(ignore_permissions=True)
	seed_conversation_offer()
	frappe.db.commit()


def seed_conversation_offer():
	"""/offer/e2e-conversation with the seeded conversation and no terms (spec 026). Safe to run twice."""
	from portal.services import offer_questions

	name = frappe.db.get_value("Campaign", {"custom_slug": "e2e-conversation"})
	doc = frappe.get_doc("Campaign", name) if name else frappe.new_doc("Campaign")
	doc.update(
		{
			"campaign_name": "E2E conversation",
			"naming_series": "SAL-CAM-.YYYY.-",
			"custom_slug": "e2e-conversation",
			"custom_headline": "Your lawn, priced",
			"custom_end_date": add_days(nowdate(), 30),
		}
	)
	doc.set("custom_questions", offer_questions.get_rows())
	doc.save(ignore_permissions=True)


SIGN_UP_EMAILS = "e2e-signup-%@example.com"


def get_spring_special_slug() -> str:
	"""The Spring special's secret address on this site, made by seed_offer_flow's zone and the catalogue (spec 029)."""
	seed_offer_flow()
	from portal.services import offer_subscription

	offer_subscription.seed_plans()
	return frappe.db.get_value("Campaign", "Spring special", "custom_slug")


def clear_offer_sign_ups() -> None:
	"""Everything an e2e sign-up made (spec 029): the customers of the e2e-signup logins and their records."""
	users = frappe.get_all("User", {"name": ["like", SIGN_UP_EMAILS]}, pluck="name")
	customers = frappe.get_all("Portal User", {"user": ["in", users or [""]]}, pluck="parent")
	frappe.db.delete("Customer Referral", {"referred_customer": ["in", customers or [""]]})
	for customer in customers:
		delete_customer_records(customer)
	for user in users:
		frappe.delete_doc("User", user, force=True, ignore_permissions=True)
	for lead in frappe.get_all("Lead", {"email_id": ["like", SIGN_UP_EMAILS]}, pluck="name"):
		frappe.delete_doc("Lead", lead, force=True, ignore_permissions=True)
	# The sign-up allows 3 calls in 5 minutes from one address; the tests run from this machine
	frappe.cache.delete(frappe.cache.make_key("rl:portal.api.promo.start_subscription:127.0.0.1"))
	frappe.db.commit()


def delete_customer_money(customer: str) -> None:
	"""A sign-up that paid now (spec 043) left a paid invoice, its Payment Request and Payment Entry."""
	for doctype, field in (
		("Payment Entry", "party"),
		("Payment Request", "party"),
		("Sales Invoice", "customer"),
	):
		for name in frappe.get_all(doctype, {field: customer}, pluck="name", order_by="creation desc"):
			doc = frappe.get_doc(doctype, name)
			if doc.docstatus == 1:
				doc.flags.ignore_links = True
				doc.cancel()
			frappe.delete_doc(doctype, name, force=True, ignore_permissions=True)
			# The checkout's log, or a later invoice of the same name opens this one's amount
			frappe.db.delete("Paystack Payment Log", {"linked_doctype": doctype, "linked_docname": name})


def delete_customer_records(customer: str) -> None:
	delete_customer_money(customer)
	for subscription in frappe.get_all("Subscription", {"party": customer}, pluck="name"):
		delete_visit_names(frappe.get_all("Service Visit", {"subscription": subscription}, pluck="name"))
		frappe.delete_doc("Subscription", subscription, force=True, ignore_permissions=True)
	for doctype in ("Address", "Contact"):
		names = frappe.get_all(
			"Dynamic Link",
			{"parenttype": doctype, "link_doctype": "Customer", "link_name": customer},
			pluck="parent",
		)
		for name in names:
			frappe.delete_doc(doctype, name, force=True, ignore_permissions=True)
	frappe.delete_doc("Customer", customer, force=True, ignore_permissions=True)


MEMBER_OFFER_ADD_ON = "SRV-POOP-SCOOP-ADDON"


def seed_member_offer_plan(package: str = "PKG-STANDARD") -> str:
	"""The demo customer's second property on a Standard plan priced from its verified drawing, and the E2E members
	offer giving a free poop scoop, not yet answered (spec 033). Returns the subscription."""
	from portal.services import notifications, offer_catalogue, offer_subscription, property_quotation

	offer_catalogue.seed()
	offer_subscription.seed_plans()
	seed_members_offer()
	campaign = frappe.get_doc("Campaign", {"custom_slug": "e2e-members-offer"})
	campaign.custom_deals = []
	campaign.append(
		"custom_deals",
		{"deal_type": "Free add-on", "label": "A free poop scoop month", "item": MEMBER_OFFER_ADD_ON},
	)
	campaign.save(ignore_permissions=True)
	address = frappe.get_doc("Address", seed_property_price(verified=1))
	lines = property_quotation.get_lines(address, package, "Weekly", [])
	result = offer_subscription.make_subscription(CUSTOMER, address.name, lines, add_days(nowdate(), 3))
	notifications.save_settings(CUSTOMER, "email", {"promotions": True})
	frappe.db.delete("DefaultValue", {"defkey": ["like", "portal_member_offer_%"]})
	user = frappe.db.get_value("Portal User", {"parent": CUSTOMER}, "user")
	frappe.defaults.set_user_default("portal_home_guide_dismissed", 1, user)
	# A payment alert hides offers (spec 073), and the other tests leave the demo customer owing money
	settle_open_invoices()
	frappe.clear_cache()
	frappe.db.commit()
	return result["subscription"]


def settle_open_invoices() -> None:
	"""Shows the demo customer's invoices as owing nothing until `restore_open_invoices`."""
	filters = {"customer": CUSTOMER, "docstatus": 1, "outstanding_amount": [">", 0]}
	for name in frappe.get_all("Sales Invoice", filters, pluck="name"):
		frappe.db.set_value("Sales Invoice", name, "outstanding_amount", 0, update_modified=False)


def restore_open_invoices() -> None:
	"""Works each balance out from the ledger again, so nothing has to be remembered."""
	from erpnext.accounts.utils import update_voucher_outstanding

	filters = {"customer": CUSTOMER, "docstatus": 1, "is_return": 0}
	for invoice in frappe.get_all("Sales Invoice", filters, ["name", "debit_to"]):
		update_voucher_outstanding("Sales Invoice", invoice.name, invoice.debit_to, "Customer", CUSTOMER)


def get_member_offer_plan_items() -> str:
	"""The items on the second property's plan, comma separated, for the member offer test."""
	address = get_second_address(CUSTOMER)
	subscription = frappe.get_doc("Subscription", {"custom_service_address": address})
	return ",".join(frappe.db.get_value("Subscription Plan", row.plan, "item") for row in subscription.plans)


def clear_member_offer_plan() -> None:
	"""The second property back to no plan and the members offer back to no deals and answered, as other tests expect."""
	restore_open_invoices()
	clear_property_price()
	campaign = frappe.get_doc("Campaign", {"custom_slug": "e2e-members-offer"})
	campaign.custom_deals = []
	campaign.save(ignore_permissions=True)
	# Answered, so the popup does not cover Home in the other tests
	from portal.services import member_offers

	user = frappe.db.get_value("Portal User", {"parent": CUSTOMER}, "user")
	frappe.defaults.set_user_default(member_offers.get_answer_key(campaign.name), "dismissed", user)
	end_referrer_sessions()
	frappe.db.commit()


def seed_member_offer_clean_up() -> str:
	"""The member offer plan, with the members offer holding a half-price clean-up instead (spec 049 Decision 14)."""
	from portal.services.offer_pricing import CLEAN_UP

	subscription = seed_member_offer_plan()
	campaign = frappe.get_doc("Campaign", {"custom_slug": "e2e-members-offer"})
	campaign.custom_deals = []
	campaign.append(
		"custom_deals",
		{
			"deal_type": "Percent off first month",
			"label": "Half-price clean-up",
			"item": CLEAN_UP,
			"value": 50,
		},
	)
	campaign.save(ignore_permissions=True)
	frappe.db.commit()
	return subscription


def clear_member_offer_clean_up() -> None:
	"""The clean-up's unpaid invoice and its order cancelled, so the demo customer owes nothing new."""
	from portal.services.offer_pricing import CLEAN_UP

	for doctype, child in (("Sales Invoice", "Sales Invoice Item"), ("Sales Order", "Sales Order Item")):
		parents = frappe.get_all(child, filters={"item_code": CLEAN_UP}, pluck="parent", distinct=True)
		for name in frappe.get_all(
			doctype,
			filters={"name": ["in", parents or [""]], "customer": CUSTOMER, "docstatus": 1},
			pluck="name",
		):
			# The checkout opened a Payment Request for the invoice: it goes first
			for request in frappe.get_all("Payment Request", {"reference_name": name}, ["name", "docstatus"]):
				request_doc = frappe.get_doc("Payment Request", request.name)
				request_doc.flags.ignore_permissions = True
				if request.docstatus == 1:
					request_doc.cancel()
				else:
					request_doc.delete(ignore_permissions=True)
			doc = frappe.get_doc(doctype, name)
			doc.flags.ignore_permissions = True
			doc.cancel()
	clear_member_offer_plan()


def seed_birthday_month() -> str:
	"""The member offer plan made Premium and seven months old, and the demo person's birthday next month, so Home shows
	the birthday card (spec 033). The next invoice stays in the future, so the scheduler bills nothing early."""
	subscription = seed_member_offer_plan("PKG-PREMIUM")
	next_month = add_months(getdate(nowdate()), 1)
	frappe.db.set_value("Subscription", subscription, "start_date", add_months(get_first_day(next_month), -7))
	user = frappe.db.get_value("Portal User", {"parent": CUSTOMER}, "user")
	frappe.db.set_value("User", user, "birth_date", f"1988-{next_month.month:02d}-09")
	frappe.db.commit()
	return subscription


def clear_birthday_month() -> None:
	user = frappe.db.get_value("Portal User", {"parent": CUSTOMER}, "user")
	frappe.db.set_value("User", user, "birth_date", None)
	clear_member_offer_plan()


STAFF_USER = "walkthrough-staff@example.com"


def make_staff_session() -> str:
	"""A Desk session for the walk-through staff user, who has no password; `end_staff_sessions` removes it."""
	from frappe.auth import CookieManager
	from frappe.sessions import Session
	from werkzeug.test import EnvironBuilder
	from werkzeug.wrappers import Request

	frappe.local.request = Request(EnvironBuilder().get_environ())
	frappe.local.request_ip = "127.0.0.1"
	frappe.local.cookie_manager = CookieManager()
	session = Session(STAFF_USER, resume=False, full_name="", user_type="System User")
	frappe.db.commit()
	return session.sid


def end_staff_sessions() -> None:
	frappe.db.delete("Sessions", {"user": STAFF_USER})
	frappe.db.commit()


def get_zone_pin_counts(zone: str = "Demo Tuesday zone") -> str:
	"""The counts the zone map should show under the map (spec 034), worked out on the server."""
	from portal.services import zone_properties

	frappe.set_user("Administrator")
	pins = zone_properties.get_pins(zone)
	count = len(pins["properties"])
	return f"{count} {'property' if count == 1 else 'properties'}"


QUOTE_CUSTOMER = "E2E Quote Customer"
QUOTE_EMAIL = "e2e-quote@example.com"


def seed_quote_link(rate: float = 1000) -> str:
	"""A submitted once-off quote of R1,000 with two optional extras (R200, R300), and its link (spec 035)."""
	from portal.services import quote_link
	from portal.tests.test_quote_link import make_once_off_quote

	frappe.set_user("Administrator")
	customer = frappe.db.get_value("Customer", {"customer_name": QUOTE_CUSTOMER})
	if not customer:
		from portal.tests.utils import make_customer_with_login

		customer = make_customer_with_login(QUOTE_EMAIL, QUOTE_CUSTOMER)
	# A big demo quote would wait for a Founder, so the limit is raised for this one submit and put back
	limit = frappe.db.get_single_value("Evergro Portal Settings", "quote_approval_limit")
	frappe.db.set_single_value("Evergro Portal Settings", "quote_approval_limit", 1_000_000)
	quotation = make_once_off_quote(
		customer,
		optional_rates=[200, 300],
		terms="<p>The balance is paid when the work is done.</p>",
		rate=rate,
	)
	frappe.db.set_single_value("Evergro Portal Settings", "quote_approval_limit", limit)
	frappe.db.commit()
	link = urlsplit(quote_link.get_quote_link(quotation.name))
	return f"{link.path}?{link.query}"


def seed_quote_page(rate: int = 6000) -> str:
	"""A fresh open quote for the quote customer with a login: a line of `rate` and one extra of R200 (spec 050).
	Earlier open quotes of that customer are closed, so Home shows this one. Returns "name|guest link"."""
	from portal.patches import add_quote_decline_and_prepay

	add_quote_decline_and_prepay.execute()
	link = seed_quote_link(rate)
	name = link.split("?")[0].rsplit("/", 1)[-1]
	customer = frappe.db.get_value("Quotation", name, "party_name")
	frappe.db.set_value(
		"Quotation",
		{"party_name": customer, "status": "Open", "name": ["!=", name]},
		"status",
		"Cancelled",
	)
	frappe.db.commit()
	return f"{name}|{link}"


def seed_plan_choice_quote() -> str:
	"""A submitted maintenance quote with every plan as an option, Standard weekly recommended, for the demo customer's
	second property (spec 061). Returns "name|guest link". Call clear_property_price after."""
	from frappe.utils import add_days, nowdate

	from portal.services import offer_catalogue, offer_subscription, property_quotation, quote_link
	from portal.tests.test_offer_subscription import use_notes_rates

	use_notes_rates()
	offer_catalogue.seed()
	offer_subscription.seed_plans()
	address = seed_property_price(verified=1)
	name = property_quotation.make_quotation(address, "PKG-STANDARD", "Weekly", [])
	quotation = frappe.get_doc("Quotation", name)
	quotation.valid_till = add_days(nowdate(), 30)
	quotation.submit()
	frappe.db.commit()
	link = urlsplit(quote_link.get_quote_link(name))
	return f"{name}|{link.path}?{link.query}"


def seed_lapsed_quote() -> str:
	"""A Pre-pay order of the quote customer left unpaid past its days and amended by the daily job's own code, with the
	quote expired (spec 050). Returns "name|guest link"."""
	from frappe.utils import add_days, nowdate

	from portal.services import prepay_expiry, quote_accept, quote_link

	name, link = seed_quote_page().split("|")
	key = link.split("key=")[-1]
	version = quote_link.get_shared_quote(name, key)["termsVersion"]
	quote_accept.accept(name, key, "Thandi Mokoena", [], version, "prepay")
	order = frappe.db.get_value("Sales Order Item", {"prevdoc_docname": name, "docstatus": 1}, "parent")
	days = frappe.db.get_single_value("Evergro Portal Settings", "prepay_unpaid_days")
	frappe.db.set_value("Sales Order", order, "custom_prepay_accepted_on", add_days(nowdate(), -days - 1))
	# Only this order: the daily job would amend the owner's own test orders too
	prepay_expiry.remove_discount(order)
	yesterday = add_days(nowdate(), -1)
	frappe.db.set_value("Quotation", name, "valid_till", yesterday)
	frappe.db.set_value("Document Share Key", {"key": key}, "expires_on", yesterday)
	frappe.db.commit()
	return f"{name}|{link}"


def make_quote_session() -> str:
	"""A session for the quote customer, so the tests need no password."""
	return make_login_session(QUOTE_EMAIL)


def seed_google_rating() -> None:
	"""A made-up cached rating for the tests only (spec 039). Call restore_google_rating after, so the dev site never
	keeps showing fake numbers (spec 041)."""
	from portal.services import google_rating

	frappe.cache.set_value(
		google_rating.CACHE_KEY,
		{
			"rating": 4.8,
			"count": 37,
			"url": "https://maps.google.com/?cid=1",
			"reviews": [
				{
					"author": "Naledi M.",
					"photo": None,
					"rating": 5,
					"text": "On time every week and the lawn has never looked better.",
					"when": "2 weeks ago",
				},
				{
					"author": "Pieter V.",
					"photo": None,
					"rating": 5,
					"text": "Friendly crew, they close the gate and send photos after each visit.",
					"when": "a month ago",
				},
				{
					"author": "Zanele K.",
					"photo": None,
					"rating": 4,
					"text": "Great value for a big garden. Easy to pay with the card on file.",
					"when": "2 months ago",
				},
			],
		},
		expires_in_sec=google_rating.CACHE_SECONDS,
	)


def clear_google_rating() -> None:
	from portal.services import google_rating

	google_rating.clear()
	frappe.db.commit()


def restore_google_rating() -> None:
	"""The real rating again: the daily job's refresh, or nothing without a place ID or key (spec 041)."""
	from portal.services import google_rating

	clear_google_rating()
	google_rating.refresh()
	frappe.db.commit()


def seed_resume_link(live: int = 1) -> str:
	"""A waitlisted lead inside the e2e zone and its resume token (spec 061). `live=0` gives a token that no longer works."""
	from portal.services import offer_property, resume_link
	from portal.tests.lead_notes import remove_leads
	from portal.tests.test_waitlist_report import make_waiting

	seed_offer_flow()
	remove_leads({"email_id": "wait-resume-e2e@example.com"})
	lead = make_waiting("Resume E2E", "8301", {"lat": -26.205, "lng": 28.005})
	frappe.db.set_value("Lead", lead, {"email_id": "wait-resume-e2e@example.com", "mobile_no": "0825550177"})
	token = resume_link.make_token(lead)
	if not int(live):
		frappe.db.set_value("Lead", lead, "status", "Converted")
	frappe.db.commit()
	return token
