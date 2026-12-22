"""Screenshot of every email the portal and frappe_paystack ship, through the real shell, with made-up sample data
(spec 068). Each is checked for one header, at most one sender card and one footer. frappe_paystack is only read.

Nothing is sent and everything made on the site is rolled back. Run again after wording changes:

  cd ~/frappe-bench/sites && flock ~/frappe-bench/.claude/test-portal.lock env PYTHONPATH=<checkout of the portal> \
      ../env/bin/python <checkout of the portal>/specs/assets/068/render_emails.py

Writes <email-name>-desktop.webp (700px) and <email-name>-mobile.webp (390px) to shots/ beside this file.
Only the test site is used.
"""

import pathlib
import re
import subprocess
import tempfile
from types import SimpleNamespace

import frappe
from frappe.email.email_body import get_formatted_html
from frappe.utils import add_days, get_url, nowdate
from PIL import Image

SITE = "test-portal.local"
SHOTS = pathlib.Path(__file__).resolve().parent / "shots"
WEBP_QUALITY = 70
CUSTOMER_EMAIL = "thandi.mokoena@example.com"
STAFF_EMAIL = "sipho.dlamini@example.com"
QUOTE_LINK = "https://example.com/quote/SAL-QTN-2026-00042?key=sample"
# What a Notification Log says, by the Notification that emails it
MESSAGES = {
	"Plan Changed": "Your plan is now Standard, every week, at R650,00 a month.",
	"Billing Day Changed": "Your billing day is now the 25th of the month.",
	"Visit Day Changed": "From Monday 4 January the crew comes on Thursdays.",
	"Card Saved": "We saved your card ending in 4242.",
	"Card Expiring": "Your card ending in 4242 expires at the end of this month.",
	"Payment Failed": "Your payment of R650,00 did not go through.",
	"Service Paused": "Your visits are on hold until invoice ACC-SINV-2026-00042 is paid.",
	"Plan Paused": "Your plan is paused until 1 March.",
	"Plan Resume Reminder": "Your plan starts again on Monday 1 March.",
	"Referral Reward Earned": "You now get 10% off your visits.",
	"Friend Started Paying": "Your friend Lerato joined with your link.",
	"Visit Done": "The crew cut your lawn and trimmed the edges today.",
	"Plan Resumed": "Your plan is running again. Your next visit is on Thursday 7 January.",
	"Visit Moved": "Your visit moved to Friday 8 January because of rain.",
}


def make_users() -> None:
	for email, first, last, roles in (
		(CUSTOMER_EMAIL, "Thandi", "Mokoena", []),
		(STAFF_EMAIL, "Sipho", "Dlamini", ["Sales User"]),
	):
		if not frappe.db.exists("User", email):
			frappe.get_doc(
				{
					"doctype": "User",
					"email": email,
					"first_name": first,
					"last_name": last,
					"send_welcome_email": 0,
					"roles": [{"role": role} for role in roles],
				}
			).insert(ignore_permissions=True)


def get_quotation(owner: str, group: str):
	return frappe._dict(
		name="SAL-QTN-2026-00042",
		owner=owner,
		customer_name="Thandi Mokoena",
		party_name="Thandi Mokoena",
		customer_group=group,
		grand_total=1250,
		transaction_date=add_days(nowdate(), -3),
		valid_till=add_days(nowdate(), 11),
		items=[frappe._dict(prevdoc_docname="SAL-QTN-2026-00042")],
	)


def get_overrides() -> dict:
	"""Jinja methods that would need real documents."""
	from portal.services.message_blocks import get_button

	return {
		"get_quote_link": lambda name: QUOTE_LINK,
		"get_neighbour_progress": lambda lead: {"count": 3, "needed": 5, "suburb": "Ratanda"},
		"get_review_ask": lambda *args, **kwargs: get_button(
			"Rate us on Google", "https://example.com/review"
		),
		"get_referral_offer_link": lambda: "https://example.com/refer/THANDI",
	}


def get_notification_doc(name: str):
	return frappe._dict(
		name="CRM-LEAD-SAMPLE",
		first_name="Thandi",
		customer_name="Thandi Mokoena",
		for_user=CUSTOMER_EMAIL,
		email_content=MESSAGES.get(name, "Sample message."),
		link="/portal/schedule",
		creation=nowdate(),
		document_type="Service Visit",
		document_name="SAMPLE-VISIT",
		grand_total=1250,
		portal_device="Safari on iPhone",
		portal_login_time="09:14",
		items=[frappe._dict(prevdoc_docname="SAL-QTN-2026-00042")],
	)


def get_template_args(group: str = "Residential", visit_booked: bool = True) -> dict:
	from portal.services import message_blocks

	visit = (
		"Your first visit is on Thursday 7 January"
		if visit_booked
		else "We will message you the date of your first visit"
	)
	quote = get_quotation(STAFF_EMAIL, group)
	return {
		**quote,
		"doc": frappe._dict(first_name="Thandi"),
		"first_name": "Thandi",
		"site_url": get_url(),
		"link": "https://example.com/set-password",
		"card_url": "https://example.com/card",
		"login_url": "https://example.com/login",
		"place": message_blocks.get_place_word(group),
		"first_visit": visit,
		"billing_day": "25th",
		"referral_link": "https://example.com/refer/THANDI",
		"referral_percent": 10,
		"security_line": message_blocks.get_security_line("standard"),
		"suburb": "Ratanda",
		"property": "12 Example Street",
		"start_date": "Monday 4 January",
		"old_weekday": "Tuesday",
		"new_weekday": "Thursday",
		"portal_url": message_blocks.get_portal_url(),
		"support_phone": message_blocks.get_support_phone(),
		"name": "ACC-SINV-2026-00042",
		"outstanding_amount": 650,
		"paid_amount": 650,
		"due_date": add_days(nowdate(), 7),
	}


def render(subject: str, body: str, context: dict) -> str:
	context = {**context, **get_overrides()}
	return get_formatted_html(frappe.render_template(subject, context), frappe.render_template(body, context))


def get_notification_variants(row: dict):
	name = row["name"]
	if row["document_type"] != "Quotation":
		yield "", {"doc": get_notification_doc(name)}
		return
	if name.startswith("Quote Follow-up"):
		yield "-person-home", {"doc": get_quotation(STAFF_EMAIL, "Residential")}
		yield "-person-business", {"doc": get_quotation(STAFF_EMAIL, "Commercial")}
		yield "-team-home", {"doc": get_quotation("Administrator", "Residential")}
		return
	yield "-home", {"doc": get_quotation(STAFF_EMAIL, "Residential")}
	yield "-business", {"doc": get_quotation(STAFF_EMAIL, "Commercial")}


def get_template_variants(row: dict):
	name = row["name"]
	if name == "Welcome":
		yield "-visit-booked", get_template_args()
		yield "-no-visit", get_template_args(visit_booked=False)
	elif name.startswith(("Quote", "Invoice Ready")):
		args = get_template_args()
		if name.startswith("Quote"):
			args["name"] = "SAL-QTN-2026-00042"
		yield "-home", args
		yield "-business", {**args, "customer_group": "Commercial", "place": "property"}
	else:
		yield "", get_template_args()


def slug(name: str) -> str:
	return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def get_extras():
	"""What is not a record: mail written by hand in Desk, a card chosen by a record, and a staff mail."""
	signature = frappe.db.get_value("User", STAFF_EMAIL, "email_signature")
	message = "<p>Hi Thandi,</p><p>Thursday works well. See you then.</p>"
	yield "desk-email-signed", get_formatted_html("Thursday", message + signature)
	quoted = "<blockquote><p>Earlier message</p><p>@evergrolandscapers</p></blockquote>"
	yield "desk-reply-with-history", get_formatted_html("Re: Thursday", message + signature + quoted)
	from portal.services.email_shell import get_sender_card

	card = get_sender_card(get_quotation(STAFF_EMAIL, "Residential"))
	yield (
		"sample-quote-sender-card",
		get_formatted_html("Quote", "<p>Hi Thandi,</p><p>Checking in.</p>" + card),
	)
	blocks = frappe.render_template(
		'{{ get_preheader("Your plan at a glance") }}{{ get_heading("Your plan") }}'
		'{{ get_summary_box([("Plan", "Standard, every week"), ("Monthly", "R650,00")]) }}'
		'{{ get_steps([["Set your password", "It takes a minute."], ["Save a card", "Pays each month."]]) }}'
		'{{ get_button("Open my portal", "https://example.com") }}'
		'{{ get_panel("Tell a friend", "Their first cut is free.", "Share my link", "https://example.com") }}',
		{},
	)
	yield "sample-body-blocks", get_formatted_html("Blocks", blocks)
	yield (
		"sample-staff-mail",
		get_formatted_html(
			"New ToDo", "<p>Phone Thandi Mokoena about quote SAL-QTN-2026-00042.</p>", header="New assignment"
		),
	)


class Sample(SimpleNamespace):
	"""A made-up document. frappe._dict cannot hold `items`, which the invoices list."""

	def __getattr__(self, name):
		return None

	def get(self, name, default=None):
		return getattr(self, name, default)


def get_bill(doctype: str = "Sales Invoice", **values) -> Sample:
	items = [Sample(item_name="Standard lawn care, every week", qty=1, amount=650, item_code="SAMPLE-PLAN")]
	return Sample(
		**{
			"doctype": doctype,
			"name": "SAL-ORD-2026-00042" if doctype == "Sales Order" else "ACC-SINV-2026-00042",
			"company": frappe.db.get_single_value("Global Defaults", "default_company"),
			"customer": "Thandi Mokoena",
			"customer_name": "Thandi Mokoena",
			"contact_email": CUSTOMER_EMAIL,
			"items": items,
			"grand_total": 650,
			"outstanding_amount": 650,
			"advance_paid": 0,
			"discount_amount": 0,
			"posting_date": nowdate(),
			"transaction_date": nowdate(),
			"delivery_date": add_days(nowdate(), 5),
			"due_date": add_days(nowdate(), 7),
			**values,
		}
	)


def get_reminder(bill: Sample, fee: int = 0, replaces: str | None = None) -> dict:
	return frappe._dict(
		invoice=bill,
		overdue_days=14,
		fee=fee,
		fee_percent="10",
		fee_days=21,
		pause_days=30,
		payable_amount=650 + fee,
		pay_url="https://example.com/pay",
		replaces=replaces,
	)


def get_card_notice(bill: Sample) -> dict:
	return frappe._dict(
		document=bill,
		card="Visa card ending 4242",
		charge_date="Wednesday 23 December",
		charge_time="06:00",
		payable_amount=650,
	)


def get_paystack_cases():
	"""(name, template, context) of every customer email of frappe_paystack."""
	invoice = get_bill()
	overdue = get_bill(due_date=add_days(nowdate(), -14))
	dunning = {"doc": overdue, "doctype": overdue.doctype, "name": overdue.name}
	subscription = get_bill(subscription="ACC-SUB-2026-00042")
	link = {"payment_url": "https://example.com/pay"}
	receipt = Sample(
		doctype="Payment Entry",
		name="ACC-PAY-2026-00042",
		company=invoice.company,
		party="Thandi Mokoena",
		party_name="Thandi Mokoena",
		paid_amount=650,
		paid_from_account_currency="ZAR",
		posting_date=nowdate(),
		mode_of_payment="Paystack",
		references=[Sample(reference_doctype="Sales Invoice", reference_name=invoice.name)],
	)
	emails, reminders = "templates/emails", "templates/reminders"
	yield "invoice-plain", f"{emails}/invoice_plain.html", {"doc": invoice, "has_pdf": True}
	card_args = {
		"card_description": "Visa card ending 4242",
		"charge_date": "Friday 1 January",
		"charge_time": "06:00",
	}
	yield (
		"invoice-card-notice",
		f"{emails}/invoice_card_notice.html",
		{"doc": invoice, "has_pdf": True, **card_args},
	)
	yield "invoice-pay-link", f"{emails}/payment_request_message.html", {"doc": invoice, **link}
	yield "invoice-pay-link-plan", f"{emails}/payment_request_message.html", {"doc": subscription, **link}
	yield (
		"sign-up-payment",
		f"{emails}/payment_request_message.html",
		{"doc": get_bill("Sales Order"), **link},
	)
	yield "receipt", f"{emails}/payment_received.html", {"doc": receipt}
	yield (
		"pos-payment-link",
		f"{emails}/pos_payment_link.html",
		{"invoice": invoice, "amount": "R650,00", "url": "https://example.com/pay", "items": invoice.items},
	)
	for name, fee, replaces in (
		("reminder_1", 0, None),
		("reminder_2", 0, None),
		("reminder_final", 65, "ACC-SINV-2026-00041"),
	):
		reminder = get_reminder(overdue, fee, replaces)
		context = {**dunning, "paystack_reminder": lambda *args, value=reminder: value}
		yield name, f"{reminders}/{name}.html", context
		yield f"staff_{name}", f"{reminders}/staff_{name}.html", context
	context = {**dunning, "paystack_card_notice": lambda *args: get_card_notice(overdue)}
	yield "card_notice", f"{reminders}/card_notice.html", context
	yield "staff_card_notice", f"{reminders}/staff_card_notice.html", context


def get_paystack_emails():
	if "frappe_paystack" not in frappe.get_installed_apps():
		return
	for name, template, context in get_paystack_cases():
		# Nothing may make a real payment link
		context = {
			**get_overrides(),
			"paystack_payment_link": lambda doc: "https://example.com/pay",
			# The portal groups real invoice rows; the sample rows are shown as they are
			"paystack_invoice_lines": lambda doc: doc.items,
			**context,
		}
		body = frappe.render_template(f"frappe_paystack/{template}", context)
		yield "paystack-" + slug(name), get_formatted_html("Evergro Landscapers", body)


def get_problems(html: str) -> list[str]:
	"""One header, at most one sender card and one footer."""
	html = re.sub(r"<blockquote.*?</blockquote>", "", html, flags=re.DOTALL)
	counts = {
		"header": html.count("Landscape%20White.png") + html.count(">evergro</p>"),
		"sender card": html.count('class="evergro-sender-card"')
		or html.count("Your Friendly Neighbourhood Landscapers"),
		"footer": html.count("All rights reserved") + html.count("lawn care in Gauteng"),
	}
	wrong = {
		"header": counts["header"] != 1,
		"sender card": counts["sender card"] > 1,
		"footer": counts["footer"] != 1,
	}
	return [f"{counts[part]} {part}" for part, is_wrong in wrong.items() if is_wrong]


def get_emails():
	from portal.services import shipped_records

	for row in shipped_records.get_rows("email_template.json"):
		for suffix, context in get_template_variants(row):
			yield slug(row["name"]) + suffix, render(row["subject"], row["response_html"], context)
	for row in shipped_records.get_rows("notification.json"):
		for suffix, context in get_notification_variants(row):
			yield (
				"notification-" + slug(row["name"]) + suffix,
				render(row["subject"], row["message"], context),
			)
	yield from get_paystack_emails()
	yield from get_extras()


def use_local_pictures(html: str, public: str) -> str:
	"""The new pictures are not in the installed copy of the app, and a test site has no /files/ logos."""
	html = html.replace(f"{get_url()}/assets/portal", public)
	html = html.replace(
		f"{get_url()}/files/Logo%20Landscape%20White.png", f"{public}/images/Logo%20Landscape%20White.png"
	)
	return html.replace(f"{get_url()}/files/Logo%20Icon%20White.png", f"{public}/images/logo-icon.svg")


def browse(*args: str) -> None:
	command = [
		"agent-browser",
		"--session",
		"render-emails-068",
		"--args",
		"--no-sandbox",
		"--allow-file-access",
	]
	subprocess.run([*command, *args], check=True, capture_output=True, timeout=90)


def capture(page: pathlib.Path, shot: pathlib.Path) -> None:
	"""A full-page screenshot, stored as WebP to keep the repository small."""
	png = page.with_suffix(".png")
	browse("open", page.as_uri())
	browse("screenshot", "--full", str(png))
	with Image.open(png) as image:
		image.convert("RGB").save(shot, quality=WEBP_QUALITY, method=6)


def main() -> None:
	frappe.init(site=SITE)
	frappe.connect()
	frappe.set_user("Administrator")
	frappe.flags.mute_emails = True
	SHOTS.mkdir(exist_ok=True)
	try:
		import portal

		print("Records read from", pathlib.Path(portal.__file__).parent)
		frappe.clear_cache()
		make_users()
		public = pathlib.Path(frappe.get_app_path("portal", "public")).as_uri()
		with tempfile.TemporaryDirectory() as folder:
			pages, problems = [], []
			for name, html in get_emails():
				page = pathlib.Path(folder) / f"{name}.html"
				problems += [f"{name}: {problem}" for problem in get_problems(html)]
				page.write_text(use_local_pictures(html, public))
				pages.append((name, page))
			for width, label in ((700, "desktop"), (390, "mobile")):
				browse("set", "viewport", str(width), "600")
				for name, page in pages:
					capture(page, SHOTS / f"{name}-{label}.webp")
			browse("close")
		print(f"{len(pages)} emails, {2 * len(pages)} screenshots in {SHOTS}")
		print("Header, card and footer:", "all right" if not problems else "; ".join(problems))
	finally:
		frappe.db.rollback()
		frappe.destroy()


main()
