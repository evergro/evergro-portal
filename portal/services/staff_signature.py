"""Every staff member's email signature (spec 068 Decision 4), kept in the standard User.email_signature.

It is written only when that field is empty, so one that staff edited is never touched. A changed name or title setting
reaches a signature after the field is emptied and the User is saved."""

import frappe
from bs4 import BeautifulSoup
from frappe import _
from frappe.utils import get_url, parse_addr
from frappe.utils.html_utils import sanitize_html

from portal.services import email_shell

NOT_STAFF = ("Administrator", "Guest")
# The text a signature's footer always holds
MARKER = "@evergrolandscapers"


def build_signature(full_name: str) -> str:
	"""Production's signature: the sign-off, the card and the footer. No year, as a stored copyright year goes stale."""
	# Absolute pictures, as the Desk's editor empties the address of one that is not
	details = email_shell.get_footer_details(base=get_url(allow_header_override=False))
	return (
		f"<p>{_('Thank you,')}</p>"
		+ email_shell.render_card(email_shell.get_person_card(full_name))
		+ email_shell.render_footer({**details, "gap": 16})
	)


def is_staff(user) -> bool:
	return bool(user.enabled and user.user_type == "System User" and user.name not in NOT_STAFF)


def is_empty(signature: str | None) -> bool:
	"""Also empty: the blank paragraph an editor leaves behind."""
	soup = BeautifulSoup(signature or "", "html.parser")
	return not soup.get_text().strip() and not soup.find("img")


def fill_signature(user, method=None) -> None:
	"""User validate."""
	if is_staff(user) and is_empty(user.email_signature) and (user.full_name or "").strip():
		user.email_signature = build_signature(user.full_name)


def fill_missing_signatures() -> None:
	"""For the staff who were there before the signatures. Safe to run twice."""
	users = frappe.get_all(
		"User",
		filters={"enabled": 1, "user_type": "System User", "name": ("not in", NOT_STAFF)},
		fields=["name", "full_name", "email_signature"],
	)
	for user in users:
		if is_empty(user.email_signature) and (user.full_name or "").strip():
			# As a save would store it, and without running a save of every User
			signature = sanitize_html(build_signature(user.full_name))
			frappe.db.set_value("User", user.name, "email_signature", signature, update_modified=False)


def get_outer_tables(soup) -> list:
	return [table for table in soup.find_all("table") if not table.find_parent(["table", "blockquote"])]


def get_letters(element) -> str:
	return "".join(element.get_text().split())


def restore_signature(communication, method=None) -> None:
	"""Communication before_insert. The Desk's editor turns a signature's card and footer into one broken table. While
	its words are unchanged, the stored tables take that table's place; an edited one is left as typed."""
	content = communication.content or ""
	if communication.sent_or_received != "Sent" or MARKER not in content or "<table" not in content:
		return
	sender = parse_addr(communication.sender or "")[1]
	signature = frappe.db.get_value("User", sender, "email_signature") if sender else None
	if not signature or MARKER not in signature:
		return
	stored = get_outer_tables(BeautifulSoup(signature, "html.parser"))
	letters = "".join(get_letters(table) for table in stored)
	soup = BeautifulSoup(content, "html.parser")
	for table in get_outer_tables(soup):
		if get_letters(table) == letters:
			table.replace_with(BeautifulSoup("".join(str(part) for part in stored), "html.parser"))
			communication.content = str(soup)
			return
