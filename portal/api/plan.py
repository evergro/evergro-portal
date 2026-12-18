"""The customer's own plan: pause, change and cancel (spec 061 Phase 6). The customer comes from the session, and every
plan name is checked against it."""

import frappe

from portal.services import plan_access, plan_cancel, plan_change, plan_contact, plan_pause
from portal.services.customer import get_customer_for_session


@frappe.whitelist(methods=["GET"])
def get_plans() -> list[dict]:
	return plan_access.get_plans(get_customer_for_session())


@frappe.whitelist(methods=["GET"])
def get_pause_options(subscription: str) -> dict:
	return plan_pause.get_options(subscription, get_customer_for_session())


@frappe.whitelist(methods=["POST"])
def pause_plan(subscription: str, months: int) -> dict | None:
	return plan_pause.pause(subscription, get_customer_for_session(), months)


@frappe.whitelist(methods=["POST"])
def confirm_resume(subscription: str) -> dict | None:
	return plan_pause.confirm_resume(subscription, get_customer_for_session())


@frappe.whitelist(methods=["POST"])
def cancel_pause(subscription: str) -> dict | None:
	return plan_pause.cancel_pause(subscription, get_customer_for_session())


@frappe.whitelist(methods=["POST"])
def resume_pause_early(subscription: str) -> dict | None:
	return plan_pause.resume_early(subscription, get_customer_for_session())


@frappe.whitelist(methods=["POST"])
def save_also_notify(subscription: str, name: str = "", phone: str = "", is_agreed: int = 0) -> dict | None:
	return plan_contact.save(subscription, get_customer_for_session(), name, phone, bool(is_agreed))


@frappe.whitelist(methods=["GET"])
def get_change_options(subscription: str) -> dict:
	return plan_change.get_options(subscription, get_customer_for_session())


@frappe.whitelist(methods=["GET"])
def get_change_preview(subscription: str, package: str, frequency: str) -> dict:
	return plan_change.get_preview(subscription, get_customer_for_session(), package, frequency)


@frappe.whitelist(methods=["POST"])
def change_plan(subscription: str, package: str, frequency: str) -> dict:
	return plan_change.change(subscription, get_customer_for_session(), package, frequency)


@frappe.whitelist(methods=["GET"])
def get_cancel_info(subscription: str) -> dict:
	return plan_cancel.get_info(subscription, get_customer_for_session())


@frappe.whitelist(methods=["POST"])
def cancel_plan(subscription: str, reason: str) -> dict:
	return plan_cancel.cancel(subscription, get_customer_for_session(), reason)
