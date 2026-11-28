import frappe
from frappe import _

# Fields the portal reads. Service Visit is shared with the crew app, so a change there must not drop one silently.
REQUIRED_FIELDS = {
	"Service Visit": [
		"customer",
		"address",
		"subscription",
		"service",
		"scheduled_date",
		"window_start",
		"window_end",
		"status",
		"reason",
		"rescheduled_to",
		"arrival_time",
		"finish_time",
		"summary",
		"notes",
		"team_note",
		"before_photo",
		"after_photo",
		"tasks",
		"crew",
	],
	"Service Visit Task": ["task"],
	"Service Visit Crew Member": ["employee", "employee_name", "allocated_hours", "actual_hours"],
}


def check_shared_doctypes():
	for doctype, fieldnames in REQUIRED_FIELDS.items():
		meta = frappe.get_meta(doctype)
		for fieldname in fieldnames:
			if not meta.has_field(fieldname):
				frappe.throw(_("{0} has no field {1}, which the portal needs.").format(doctype, fieldname))
