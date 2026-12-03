import frappe

from portal.services import rollout


@frappe.whitelist(methods=["POST"])
def invite_customers(customers: str, resend: int = 0) -> list[dict]:
	"""Staff only. `customers` is a JSON list of names. Each gets a login and one invite email."""
	return rollout.invite_customers(frappe.parse_json(customers), bool(resend))


@frappe.whitelist(methods=["GET"])
def get_rollout_status(customers: str) -> list[dict]:
	"""Staff only. `customers` is a JSON list of names. Returns their rollout rows."""
	frappe.only_for(("System Manager", "Sales Manager"))
	return rollout.get_rollout_rows(frappe.parse_json(customers))
