"""Screenshot of every email the portal and frappe_paystack ship, through the real shell, with made-up sample data
(spec 068). Each is checked for one header, at most one sender card and one footer. frappe_paystack is only read.

Emails staff send by hand are passed through the Desk's editor first, with the sender's signature, as the customer
gets them. Each portal email is also checked for one main button and no raw Jinja, and its words are written to
rendered-emails.md beside this file.

Nothing is sent and everything made on the site is rolled back. Run again after wording changes:

  cd ~/frappe-bench/sites && flock ~/frappe-bench/.claude/test-portal.lock env PYTHONPATH=<checkout of the portal> \
      ../env/bin/python <checkout of the portal>/specs/assets/068/render_emails.py

Writes <email-name>-desktop.webp (700px) and <email-name>-mobile.webp (390px) to shots/ beside this file.
Only the test site is used.
"""

import json
import pathlib
import re
import subprocess
import tempfile
from types import SimpleNamespace

import frappe
from bs4 import BeautifulSoup
from frappe.email.email_body import get_formatted_html
from frappe.utils import add_days, get_url, nowdate
from PIL import Image

SITE = "test-portal.local"
SHOTS = pathlib.Path(__file__).resolve().parent / "shots"
WORDS = SHOTS.parent / "rendered-emails.md"
QUOTE = "SAL-QTN-2026-00042"
ADDRESS = "SAMPLE-ADDRESS"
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
	"Service Paused": "An invoice is overdue, so your visits are on hold until it is paid.",
	"Plan Paused": "Your plan is paused until 1 March.",
	"Plan Resume Reminder": "Your plan starts again on Monday 1 March.",
	"Referral Reward Earned": "You now get 10% off your visits.",
	"Friend Started Paying": "Your friend Lerato joined with your link.",
	"Visit Done": "The crew cut your lawn and trimmed the edges today.",
	"Plan Resumed": "Your plan is running again. Your next visit is on Thursday 7 January.",
	"Visit Moved": "Sorry, we had to move your visit on Thursday 7 January to Friday 8 January. Reason: Rain.",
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


def make_sample_records() -> None:
	"""The rows a message looks up by name. Rolled back with everything else."""
	soon = add_days(nowdate(), 7)
	for values in (
		{"doctype": "Address", "name": ADDRESS, "address_line1": "12 Example Street"},
		{"doctype": "Service Visit", "name": "SAMPLE-VISIT", "scheduled_date": "2027-01-08"},
		{"doctype": "Service Visit", "name": "SAMPLE-DECLINED", "scheduled_date": "2027-01-07"},
		{"doctype": "Paystack Payment Log", "name": "SAMPLE-LOG", "linked_docname": "ACC-SINV-2026-00042"},
		{
			"doctype": "Subscription",
			"name": "SAMPLE-PLAN-SUB",
			"custom_paused_from": soon,
			"custom_paused_until": add_days(nowdate(), 60),
			"custom_service_address": ADDRESS,
		},
		{"doctype": "Sales Order", "name": "SAMPLE-ORDER", "grand_total": 1450},
		{
			"doctype": "Sales Order Item",
			"name": "SAMPLE-ORDER-ROW",
			"parent": "SAMPLE-ORDER",
			"parenttype": "Sales Order",
			"prevdoc_docname": QUOTE,
			"docstatus": 1,
		},
	):
		frappe.get_doc(values).db_insert()


def get_quotation(owner: str, group: str):
	return Sample(
		name=QUOTE,
		owner=owner,
		customer_name="Thandi Mokoena",
		party_name="Thandi Mokoena",
		customer_group=group,
		grand_total=1250,
		transaction_date=add_days(nowdate(), -3),
		valid_till=add_days(nowdate(), 11),
		shipping_address_name=ADDRESS,
		items=[Sample(prevdoc_docname=QUOTE, custom_is_optional=1)],
	)


def get_overrides(kind: str = "plan", is_held: bool = True) -> dict:
	"""Jinja methods that would need real documents."""
	from portal.services.message_blocks import get_panel

	return {
		"get_quote_link": lambda name: QUOTE_LINK,
		"get_quote_kind": lambda name: kind,
		"is_visit_hold_on": lambda customer: is_held,
		"get_neighbour_progress": lambda lead: {"count": 3, "needed": 5, "suburb": "Ratanda"},
		"get_review_panel": lambda *args: get_panel(
			"Happy with the work?",
			"A short Google review helps other people near you find us.",
			"Rate us on Google",
			"https://example.com/review",
		),
		"get_referral_offer_link": lambda: "https://example.com/refer/THANDI",
	}


def get_notification_doc(name: str, title: str = ""):
	documents = {"Plan Paused": "SAMPLE-PLAN-SUB", "Payment Failed": "SAMPLE-LOG"}
	items = [Sample(prevdoc_docname=QUOTE)]
	return Sample(
		name="CRM-LEAD-SAMPLE",
		subject=title,
		first_name="Thandi",
		customer_name="Thandi Mokoena",
		for_user=CUSTOMER_EMAIL,
		email_content=MESSAGES.get(name, "Sample message."),
		link="/portal/schedule",
		creation=nowdate(),
		document_type="Service Visit",
		document_name=documents.get(name, "SAMPLE-VISIT"),
		grand_total=1250,
		portal_device="Safari on iPhone",
		portal_login_time="09:14",
		items=items,
	)


def get_template_args(group: str = "Residential", visit_booked: bool = True) -> dict:
	from portal.services import message_blocks

	quote = get_quotation(STAFF_EMAIL, group)
	return {
		**vars(quote),
		"doc": frappe._dict(first_name="Thandi"),
		"customer": "Thandi Mokoena",
		"posting_date": nowdate(),
		"references": [{"reference_doctype": "Sales Invoice", "reference_name": "ACC-SINV-2026-00042"}],
		"first_name": "Thandi",
		"site_url": get_url(),
		"link": "https://example.com/set-password",
		"card_url": "https://example.com/card",
		"login_url": "https://example.com/login",
		"place": message_blocks.get_place_word(group),
		"first_visit_date": "Thursday 7 January" if visit_booked else None,
		"billing_day": "25th" if visit_booked else "billing day",
		"referral_link": "https://example.com/refer/THANDI",
		"referral_percent": 10,
		"referral_cap": 50,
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


def render(subject: str, body: str, context: dict, overrides: dict | None = None) -> tuple[str, str]:
	"""(subject, message), before the shell."""
	context = {**context, **get_overrides(**(overrides or {}))}
	return frappe.render_template(subject, context), frappe.render_template(body, context)


def get_notification_variants(row: dict):
	name = row["name"]
	if name == "Service Paused":
		yield "-on-hold", {"doc": get_notification_doc(name, "Visits on hold")}, {}
		overdue = get_notification_doc(name, "Payment overdue")
		overdue.email_content = "An invoice is overdue. Please pay it as soon as you can."
		yield "-overdue", {"doc": overdue}, {}
	elif name == "Visit Moved":
		yield "", {"doc": get_notification_doc(name, "Visit moved")}, {}
		declined = get_notification_doc(name, "Move request declined")
		declined.email_content = "Sorry, we could not move your visit. It stays on Thursday 7 January."
		declined.document_name = "SAMPLE-DECLINED"
		yield "-declined", {"doc": declined}, {}
	elif row["document_type"] != "Quotation":
		yield "", {"doc": get_notification_doc(name)}, {}
	elif name.startswith("Quote Follow-up"):
		yield "-person", {"doc": get_quotation(STAFF_EMAIL, "Residential")}, {}
		yield "-team", {"doc": get_quotation("Administrator", "Commercial")}, {}
	elif name == "Quote Sent":
		yield "-plan", {"doc": get_quotation(STAFF_EMAIL, "Residential")}, {}
		yield "-upgrade", {"doc": get_quotation(STAFF_EMAIL, "Residential")}, {"kind": "upgrade"}
		yield "-once-off", {"doc": get_quotation(STAFF_EMAIL, "Commercial")}, {"kind": "once"}
	else:
		yield "", {"doc": get_quotation(STAFF_EMAIL, "Residential")}, {}


def get_template_variants(row: dict):
	name = row["name"]
	args = get_template_args()
	if name.startswith("Quote"):
		args["name"] = QUOTE
	if name == "Welcome":
		yield "-visit-booked", args, {}
		yield "-no-visit", get_template_args(visit_booked=False), {}
	elif name == "Payment Received (send by hand)":
		yield "", {**args, "name": "ACC-PAY-2026-00042"}, {}
	elif name == "Service Paused (send by hand)":
		yield "-on-hold", args, {}
		yield "-overdue", args, {"is_held": False}
	else:
		yield "", args, {}


def through_editor(message: str, folder: pathlib.Path) -> str:
	"""What the Desk's Email dialog makes of a template with the sender's signature under it."""
	from portal.services.staff_signature import restore_signature

	signature = frappe.db.get_value("User", STAFF_EMAIL, "email_signature")
	quill = pathlib.Path(frappe.get_app_path("frappe")).parent / "node_modules/quill/dist/quill.js"
	page = folder / "editor.html"
	page.write_text(
		f'<!DOCTYPE html><meta charset="utf-8"><div id="e"></div><script src="{quill.as_uri()}"></script><script>'
		'const q = new Quill("#e", {modules: {table: true}});'
		f"q.setContents(q.clipboard.convert({{html: {json.dumps(message + '<br>' + signature).replace('</', '<' + chr(92) + '/')}, text: ''}}));"
		"window.out = q.root.innerHTML;</script>"
	)
	browse("open", page.as_uri())
	typed = json.loads(browse("eval", "window.out"))
	mail = frappe.get_doc(
		{
			"doctype": "Communication",
			"sent_or_received": "Sent",
			"sender": STAFF_EMAIL,
			"content": f'<div class="ql-editor read-mode">{typed}</div>',
		}
	)
	restore_signature(mail)
	return mail.content


def slug(name: str) -> str:
	return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def get_extras():
	"""What is not a record: mail written by hand in Desk, a card chosen by a record, and a staff mail."""
	signature = frappe.db.get_value("User", STAFF_EMAIL, "email_signature")
	message = "<p>Hi Thandi,</p><p>Thursday works well. See you then.</p>"
	yield "desk-email-signed", get_formatted_html("Thursday", message + signature)
	quoted = "<blockquote><p>Earlier message</p><p>@evergrolandscapers</p></blockquote>"
	yield "desk-reply-with-history", get_formatted_html("Re: Thursday", message + signature + quoted)
	yield (
		"sample-staff-mail",
		get_formatted_html(
			"New ToDo", "<p>Phone Thandi Mokoena about quote SAL-QTN-2026-00042.</p>", header="New assignment"
		),
	)


class Sample(SimpleNamespace):
	"""A made-up document. frappe._dict cannot hold `items`, which quotes and invoices list."""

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
			"currency": "ZAR",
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


def get_reminder(days: int, fee: int = 0, replaces: str | None = None) -> dict:
	return frappe._dict(
		invoice=get_bill(due_date=add_days(nowdate(), -days)),
		overdue_days=days,
		fee=fee,
		fee_percent="10",
		fee_days=14,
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
	# The days reminders go out on; the late fee comes with the last
	for name, days, fee, replaces in (
		("reminder_1", 3, 0, None),
		("reminder_2", 7, 0, None),
		("reminder_final", 14, 65, "ACC-SINV-2026-00041"),
	):
		reminder = get_reminder(days, fee, replaces)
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
		yield "paystack-" + slug(name), body


def get_problems(html: str) -> list[str]:
	"""One header, at most one sender card and one footer."""
	html = re.sub(r"<blockquote.*?</blockquote>", "", html, flags=re.DOTALL)
	counts = {
		"header": html.count("Landscape%20White.png") + html.count(">evergro</p>"),
		"sender card": html.count('class="evergro-sender-card"')
		or html.count("Your Friendly Neighbourhood Landscapers"),
		"footer": html.count("All rights reserved"),
	}
	wrong = {
		"header": counts["header"] != 1,
		"sender card": counts["sender card"] > 1,
		"footer": counts["footer"] != 1,
	}
	return [f"{counts[part]} {part}" for part, is_wrong in wrong.items() if is_wrong]


def get_record_emails(folder: pathlib.Path):
	"""(name, subject, message) of every portal record, rendered."""
	from portal.services import shipped_records

	for row in shipped_records.get_rows("email_template.json"):
		if row["name"].startswith("Security Line"):
			continue
		for suffix, context, overrides in get_template_variants(row):
			subject, message = render(row["subject"], row["response_html"], context, overrides)
			if row["name"].endswith("(send by hand)"):
				message = through_editor(message, folder)
			yield slug(row["name"]) + suffix, subject, message
	for row in shipped_records.get_rows("notification.json"):
		for suffix, context, overrides in get_notification_variants(row):
			subject, message = render(row["subject"], row["message"], context, overrides)
			yield "notification-" + slug(row["name"]) + suffix, subject, message


def get_record_problems(name: str, subject: str, message: str) -> list[str]:
	soup = BeautifulSoup(message, "html.parser")
	if "by-hand" in name:
		buttons = [link for link in soup.select("strong a")]
	else:
		buttons = [link for link in soup.select("a") if "padding:11px 20px" in link.get("style", "")]
		buttons = [link for link in buttons if "color:#ffffff;border" in link["style"]]
	# The campaign offer keeps its own design and button
	problems = [] if len(buttons) == 1 or "campaign" in name else [f"{len(buttons)} main buttons"]
	if "{{" in message + subject or "{%" in message + subject:
		problems.append("raw Jinja")
	return problems


def get_text(message: str) -> tuple[str, str]:
	"""(preheader, the words as lines) of a message, with link addresses kept beside the link words."""
	soup = BeautifulSoup(message, "html.parser")
	hidden = soup.select_one(".evergro-preheader")
	preheader = hidden.extract().get_text(" ", strip=True) if hidden else ""
	for link in soup.select("a"):
		label, url = link.get_text(" ", strip=True), link.get("href", "")
		link.replace_with(label if label == url else f"{label} [{url}]")
	# Inner rows first, so a step's number joins its words
	for row in reversed(soup.select("tr")):
		cells = [cell.get_text(" ", strip=True) for cell in row.find_all("td", recursive=False)]
		if len(cells) > 1:
			row.replace_with(soup.new_string("\n" + " | ".join(cells) + "\n"))
	for element in soup.select("p, h1, li, tr, br, td, table"):
		element.append("\n")
	lines = [" ".join(line.split()) for line in soup.get_text().splitlines()]
	return preheader, "\n".join(line for line in lines if line)


def get_words(name: str, subject: str, preheader: str, text: str) -> str:
	preheader = preheader or "none"
	return (
		f"## {name}\n\n- Subject: {subject}\n- Preheader: {preheader}\n"
		f"- Screenshots: [phone](shots/{name}-mobile.webp), [desktop](shots/{name}-desktop.webp)\n\n"
		f"![{name} on a phone](shots/{name}-mobile.webp)\n\n```text\n{text}\n```\n"
	)


def get_emails(folder: pathlib.Path, problems: list, words: list):
	for name, subject, message in get_record_emails(folder):
		problems += [f"{name}: {problem}" for problem in get_record_problems(name, subject, message)]
		words.append(get_words(name, subject, *get_text(message)))
		yield name, get_formatted_html(subject, message)
	for name, body in get_paystack_emails():
		words.append(get_words(name, "set by frappe_paystack when it sends", *get_text(body)))
		yield name, get_formatted_html("Evergro Landscapers", body)
	yield from get_extras()


def use_local_pictures(html: str, public: str) -> str:
	"""The new pictures are not in the installed copy of the app, and a test site has no /files/ logos."""
	html = html.replace(f"{get_url()}/assets/portal", public)
	html = html.replace(
		f"{get_url()}/files/Logo%20Landscape%20White.png", f"{public}/images/Logo%20Landscape%20White.png"
	)
	return html.replace(f"{get_url()}/files/Logo%20Icon%20White.png", f"{public}/images/logo-icon.svg")


def browse(*args: str) -> str:
	command = [
		"agent-browser",
		"--session",
		"render-emails-068",
		"--args",
		"--no-sandbox",
		"--allow-file-access",
	]
	done = subprocess.run([*command, *args], check=True, capture_output=True, text=True, timeout=90)
	return done.stdout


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
		make_sample_records()
		for old in SHOTS.glob("*.webp"):
			old.unlink()
		public = pathlib.Path(frappe.get_app_path("portal", "public")).as_uri()
		with tempfile.TemporaryDirectory() as folder:
			pages, problems, words = [], [], []
			for name, html in get_emails(pathlib.Path(folder), problems, words):
				page = pathlib.Path(folder) / f"{name}.html"
				problems += [f"{name}: {problem}" for problem in get_problems(html)]
				page.write_text(use_local_pictures(html, public))
				pages.append((name, page))
			for width, label in ((700, "desktop"), (390, "mobile")):
				browse("set", "viewport", str(width), "600")
				for name, page in pages:
					capture(page, SHOTS / f"{name}-{label}.webp")
			browse("close")
		WORDS.write_text(
			"# Every email, as rendered (spec 068)\n\nMade by `render_emails.py` with made-up sample data. "
			"Every email also has the green header, one sender card and the footer, which are not repeated in the "
			"words below. Emails sent by hand are shown as the Desk's editor sends them.\n\n"
			+ "\n".join(words)
		)
		print(f"{len(pages)} emails, {2 * len(pages)} screenshots in {SHOTS}")
		print("Header, card, footer, button and Jinja:", "all right" if not problems else "; ".join(problems))
	finally:
		frappe.db.rollback()
		frappe.destroy()


main()
