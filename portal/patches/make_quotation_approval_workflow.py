"""The founder's approval of a quote above the limit (spec 035 Decision 7). Safe to run twice: a record that exists is
left as staff may have changed it.

A patch, not fixtures: fixtures load in file-name order, so the Workflow would load before its Role and states."""

import frappe

from portal.services.quote_approval import (
	APPROVER_ROLES,
	FOUNDER,
	PENDING,
	SALES_ROLES,
	WORKFLOW,
	get_limit_condition,
)

STATES = [("Draft", "Primary"), (PENDING, "Warning"), ("Approved", "Success"), ("Cancelled", "Danger")]
ACTIONS = ["Submit", "Request approval", "Approve", "Reject", "Cancel"]


def execute():
	if not frappe.db.exists("Role", FOUNDER):
		frappe.get_doc({"doctype": "Role", "role_name": FOUNDER, "desk_access": 1}).insert(
			ignore_permissions=True
		)
	for state, style in STATES:
		if not frappe.db.exists("Workflow State", state):
			frappe.get_doc(
				{"doctype": "Workflow State", "workflow_state_name": state, "style": style}
			).insert(ignore_permissions=True)
	for action in ACTIONS:
		if not frappe.db.exists("Workflow Action Master", action):
			frappe.get_doc({"doctype": "Workflow Action Master", "workflow_action_name": action}).insert(
				ignore_permissions=True
			)
	if not frappe.db.exists("Workflow", WORKFLOW):
		make_workflow()


def make_workflow():
	sales = SALES_ROLES[0]
	transitions = [
		("Draft", "Submit", "Approved", sales, get_limit_condition("<=")),
		("Draft", "Request approval", PENDING, sales, get_limit_condition(">")),
		("Approved", "Cancel", "Cancelled", sales, None),
	]
	for role in APPROVER_ROLES:
		transitions += [
			(PENDING, "Approve", "Approved", role, None),
			(PENDING, "Reject", "Draft", role, None),
		]
	frappe.get_doc(
		{
			"doctype": "Workflow",
			"workflow_name": WORKFLOW,
			"document_type": "Quotation",
			"is_active": 1,
			# ERPNext's own status (Open, Ordered, Expired) stays what the list and the follow-ups read
			"override_status": 1,
			# Off: Frappe would email every Sales User a PDF of each new draft. The Founder filters Pending approval
			"send_email_alert": 0,
			"workflow_state_field": "workflow_state",
			"states": [
				{"state": "Draft", "doc_status": "0", "allow_edit": sales},
				{"state": PENDING, "doc_status": "0", "allow_edit": FOUNDER},
				{"state": "Approved", "doc_status": "1", "allow_edit": sales},
				{"state": "Cancelled", "doc_status": "2", "allow_edit": sales},
			],
			"transitions": [
				{
					"state": state,
					"action": action,
					"next_state": next_state,
					"allowed": role,
					"condition": condition,
				}
				for state, action, next_state, role, condition in transitions
			],
		}
	).insert(ignore_permissions=True)
