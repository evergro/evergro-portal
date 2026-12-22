"""The addresses behind the buttons. A Meta URL button is a fixed address with one value at its end, so the fixed part
is this site and the value is the rest of the link."""

from urllib.parse import quote

import frappe
from frappe.utils import get_url
from frappe.utils.verified_command import get_signed_params

OPEN_LINK = "api/method/portal.api.whatsapp.open_link"
# What may stand in an address as it is; Meta refuses the rest unless percent encoded
URL_SAFE = "/?&=%:#+,;@-._~!$'()*"


def get_site_url(path: str = "") -> str:
	base = get_url(allow_header_override=False).rstrip("/")
	return f"{base}/{path.lstrip('/')}" if path else base


def get_button_path(link: str | None) -> str:
	"""The end of the button's address. A link to another site goes through a signed redirect of ours, so it still works
	and nobody can use the site to send people anywhere else."""
	link = link or "/portal"
	base = get_site_url() + "/"
	if link.startswith(base):
		link = link[len(base) :]
	elif "://" in link:
		link = f"{OPEN_LINK}?{get_signed_params({'to': link})}"
	return quote(link.lstrip("/"), safe=URL_SAFE) or "portal"


def get_document_url(path: str) -> str:
	"""A full address Meta can fetch a file from."""
	return path if "://" in path else get_site_url(path)
