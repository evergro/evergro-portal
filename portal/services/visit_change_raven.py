"""Posts skips and requests to move a visit to the Raven channel "Skip and reschedule requests" (spec 042 Decision 12).

Only when Raven is installed on the site: the portal works without it, and the ToDos are the alert that must not fail.
The bot, workspace and channel are made after every migrate (`set_up`), as Administrator: Raven makes the session user
a member of a new workspace, and during a post the session user is the customer."""

import frappe

BOT = "Evergro Portal"
CHANNEL = "Skip and reschedule requests"
WORKSPACE = "Evergro"


def is_raven_installed() -> bool:
	return "raven" in frappe.get_installed_apps()


def set_up() -> None:
	"""after_migrate, safe to run again: the bot, a workspace when the site has none, and the channel."""
	if not is_raven_installed():
		return
	get_bot()
	get_channel(get_workspace())


def post(visit, text: str, users: list[str]) -> None:
	"""Never stops the skip or the request: a Raven failure is logged and the ToDos still go out."""
	if not is_raven_installed():
		return
	frappe.db.savepoint("raven_post")
	try:
		channel = get_channel(get_workspace(must_exist=True))
		add_members(channel, users)
		get_bot().send_message(channel, text, link_doctype=visit.doctype, link_document=visit.name)
	except Exception:
		frappe.db.rollback(save_point="raven_post")
		frappe.log_error(
			title="Raven post failed", reference_doctype=visit.doctype, reference_name=visit.name
		)


def get_bot():
	if not frappe.db.exists("Raven Bot", BOT):
		frappe.get_doc(
			{
				"doctype": "Raven Bot",
				"bot_name": BOT,
				"description": "Posts customer requests from the portal.",
			}
		).insert(ignore_permissions=True)
	return frappe.get_doc("Raven Bot", BOT)


def get_workspace(must_exist: bool = False) -> str:
	workspace = frappe.db.get_value("Raven Workspace", {}, "name", order_by="creation asc")
	if workspace:
		return workspace
	if must_exist:
		frappe.throw(f"No Raven workspace. Run a migrate to make {WORKSPACE}.")
	doc = frappe.get_doc({"doctype": "Raven Workspace", "workspace_name": WORKSPACE, "type": "Public"})
	return doc.insert(ignore_permissions=True).name


def get_channel(workspace: str) -> str:
	# Raven stores the name in lower case with dashes
	channel_name = CHANNEL.lower().replace(" ", "-")
	existing = frappe.db.get_value("Raven Channel", {"channel_name": channel_name, "workspace": workspace})
	if existing:
		return existing
	channel = frappe.get_doc(
		{
			"doctype": "Raven Channel",
			"channel_name": CHANNEL,
			"channel_description": "Customers who skip a visit or ask to move one in the portal.",
			"type": "Private",
			"workspace": workspace,
		}
	)
	# The session user is the customer, who must not become a member
	channel.flags.do_not_add_member = True
	channel.flags.ignore_channel_member_check = True
	return channel.insert(ignore_permissions=True).name


def add_members(channel: str, users: list[str]) -> None:
	"""Every accepting user who has Raven (a Raven User) is in the channel."""
	raven_users = frappe.get_all(
		"Raven User", filters={"user": ["in", users or [""]], "enabled": 1}, pluck="name"
	)
	members = set(frappe.get_all("Raven Channel Member", filters={"channel_id": channel}, pluck="user_id"))
	for user in raven_users:
		if user in members:
			continue
		member = frappe.get_doc({"doctype": "Raven Channel Member", "channel_id": channel, "user_id": user})
		member.flags.ignore_system_message = True
		member.insert(ignore_permissions=True)
