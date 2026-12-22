"""The office closes visits (spec 072): one by one under a row lock, so a second person, a visit moved or skipped while
the list was open and a second click change nothing and are reported."""

import frappe
from frappe import _
from frappe.utils import getdate, nowdate

from portal.services import customer_notifications, visit_changes, visit_hold, visit_progress
from portal.services.serializers import get_visit_date_text

VISIT = "Service Visit"


def get_open_visits(last_day) -> list:
	"""Upcoming visits dated up to `last_day`, the oldest first."""
	return frappe.get_all(
		VISIT,
		filters={"status": "Upcoming", "scheduled_date": ["<=", last_day]},
		fields=[
			"name",
			"scheduled_date",
			"customer",
			"address",
			"window_start",
			"window_end",
			"arrival_time",
			"finish_time",
			"customer_request",
		],
		order_by="scheduled_date asc, name asc",
	)


def complete(names: list[str]) -> dict:
	return close_each(names, get_completion_obstacle, mark_completed)


def mark_not_done(names: list[str], reason: str) -> dict:
	"""The visit did not happen: Skipped with the reason, which the customer reads."""
	reason = (reason or "").strip()
	if not reason:
		frappe.throw(_("Say why the visit did not happen. The customer reads it."), frappe.ValidationError)
	return close_each(names, get_obstacle, lambda visit: mark_skipped(visit, reason))


def close_each(names: list[str], find_obstacle, close) -> dict:
	"""Returns the closed visits and the ones left alone, each with why. One bad visit does not stop the others."""
	frappe.has_permission(VISIT, "write", throw=True)
	closed, left = [], []
	# Sorted, so two people closing the same rows lock them in the same order
	for name in sorted(set(names)):
		frappe.db.savepoint("visit_closing")
		try:
			obstacle = close_one(name, find_obstacle, close)
		except frappe.ValidationError as error:
			frappe.db.rollback(save_point="visit_closing")
			obstacle = str(error)
		if obstacle:
			left.append({"visit": name, "reason": obstacle})
		else:
			closed.append(name)
	return {"closed": closed, "left": left}


def close_one(name: str, find_obstacle, close) -> str | None:
	if not frappe.db.exists(VISIT, name):
		return _("It no longer exists.")
	visit = frappe.get_doc(VISIT, name, for_update=True)
	visit.check_permission("write")
	obstacle = find_obstacle(visit)
	if not obstacle:
		close(visit)
	return obstacle


def get_obstacle(visit) -> str | None:
	if visit.status != "Upcoming":
		return _("Someone already changed it: it is {0}.").format(_(visit.status))
	if getdate(visit.scheduled_date) > getdate():
		return _("Its day has not come yet.")
	return None


def get_completion_obstacle(visit) -> str | None:
	"""Completed is a claim that the work was done, so a doubtful visit is left for a person to open."""
	obstacle = get_obstacle(visit)
	if obstacle:
		return obstacle
	if visit_hold.get_hold(visit):
		return _("It was on hold. Open it, or use Did not happen.")
	if visit.customer_request == visit_changes.REQUESTED:
		return _("The customer asked to move it. Answer that on the visit first.")
	return None


def mark_completed(visit) -> None:
	# The Visit Done message is the document's own, and only for a recent day
	visit.status = "Completed"
	visit.save()


def mark_skipped(visit, reason: str) -> None:
	visit.update({"status": "Skipped", "reason": reason})
	visit.save()
	if visit_progress.is_recent(visit):
		tell_not_done(visit, reason)


def tell_not_done(visit, reason: str) -> None:
	date_text = get_visit_date_text(getdate(visit.scheduled_date or nowdate()))
	customer_notifications.notify(
		visit.customer,
		"Visit Skipped",
		_("Visit not done"),
		_("Sorry, we could not do your visit on {0}. Reason: {1}").format(date_text, reason),
		f"/portal/schedule/{visit.name}",
		(VISIT, visit.name),
	)
