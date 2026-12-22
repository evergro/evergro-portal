"""The customer's own plan: pause and upgrade (spec 061 Phase 6). The customer comes from the session, and every
plan name is checked against it."""

import frappe

from portal.services import plan_access, plan_pause, plan_upgrade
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
def get_upgrade_link(subscription: str) -> dict:
	"""The quote page where the customer picks a higher plan (spec 065)."""
	return plan_upgrade.get_link(subscription, get_customer_for_session())
