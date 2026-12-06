"""Only an approver publishes a blog post (spec 058).

Staff and the AI employee write posts as Bloggers and send them for review. The `Blog Post Review` workflow sets
`published` when a Website Manager approves, and this check stops a writer ticking it by hand or over the API."""

import frappe
from frappe import _

APPROVER_ROLE = "Website Manager"


def ensure_only_approvers_publish(post, method=None) -> None:
	if not post.published or not post.has_value_changed("published"):
		return
	if APPROVER_ROLE not in frappe.get_roles():
		frappe.throw(
			_("Only a {0} can publish a blog post. Send it for review instead.").format(APPROVER_ROLE),
			frappe.PermissionError,
		)
