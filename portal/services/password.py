import frappe
from frappe import _
from frappe.auth import MAX_PASSWORD_SIZE, get_login_attempt_tracker
from frappe.core.doctype.user.user import test_password_strength
from frappe.utils import today
from frappe.utils.password import check_password
from frappe.utils.password import update_password as set_password

from portal.services import login_security


class WrongPassword(frappe.ValidationError):
	pass


class TooManyTries(frappe.ValidationError):
	pass


class WeakPassword(frappe.ValidationError):
	pass


def update_password(old_password: str, new_password: str) -> None:
	"""Change the logged in User's password. This device stays logged in; every other session is logged out."""
	user = frappe.session.user
	check_new_password_size(new_password)
	check_current_password(user, old_password)
	check_strength(new_password)
	set_password(user, new_password, logout_all_sessions=True)
	# Frappe's own reset does this too; the "force reset after N days" policy reads it
	frappe.db.set_value("User", user, "last_password_reset_date", today())
	# The Notification "Password Changed" listens for this method (spec 061)
	login_security.notify_password_changed(user)


def check_new_password_size(new_password: str) -> None:
	if not new_password:
		frappe.throw(_("Enter a new password."), WeakPassword)
	if len(new_password) > MAX_PASSWORD_SIZE:
		frappe.throw(_("That password is too long."), WeakPassword)


def check_current_password(user: str, old_password: str) -> None:
	"""A wrong current password counts as a failed login, so a stolen session cannot guess it for ever."""
	tracker = get_login_attempt_tracker(user, raise_locked_exception=False)
	if not tracker.is_user_allowed():
		frappe.throw(_("Too many wrong passwords. Wait a few minutes and try again."), TooManyTries)
	try:
		check_password(user, old_password or "", delete_tracker_cache=False)
	except frappe.AuthenticationError:
		tracker.add_failure_attempt()
		frappe.throw(_("Your current password is not right."), WrongPassword)
	tracker.add_success_attempt()


def check_strength(new_password: str) -> None:
	# This one sets password_policy_validation_passed; frappe.utils.password_strength does not (spec 007 Phase 0).
	# It returns nothing when the site's password policy is off, and then Frappe accepts any password.
	strength = test_password_strength(new_password)
	if strength and not strength["feedback"]["password_policy_validation_passed"]:
		feedback = strength["feedback"]
		hint = feedback.get("warning") or next(iter(feedback.get("suggestions") or []), "")
		frappe.throw(_("Choose a stronger password. {0}").format(hint).strip(), WeakPassword)
