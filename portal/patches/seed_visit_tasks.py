import frappe

from portal.services import visit_tasks

MOWING = "Mowing and edging"
GREEN_WASTE = "Green waste removal, up to 200 kg"
# Item codes from specs 025 and 038. An item this site lacks is skipped, never made
TASKS = {
	"SVC-LAWN-SM": [MOWING],
	"SVC-LAWN-MED": [MOWING],
	"SVC-LAWN-LG": [MOWING],
	"SVC-LAWN-XL": [MOWING],
	"SVC-PAVE": ["Hard surface blowing"],
	"SVC-BEDS": ["Flower bed maintenance"],
	"PKG-ESSENTIAL": [GREEN_WASTE],
	"PKG-STANDARD": [GREEN_WASTE, "Flower bed maintenance", "Hard surface weed control"],
	"PKG-PREMIUM": [GREEN_WASTE, "Flower bed maintenance", "Hard surface weed control"],
	"SVC-GREENCARE-SM": ["Lawn fertilization and weed control"],
	"SVC-GREENCARE-MED": ["Lawn fertilization and weed control"],
	"SVC-GREENCARE-LG": ["Lawn fertilization and weed control"],
	"SRV-PAVE-WEED-ADDON": ["Pavement weed control"],
	"SRV-POOP-SCOOP-ADDON": ["Dog waste scoop"],
	"SRV-POOL-SKIM-ADDON": ["Pool surface skim"],
	"SRV-BUNDLE-POOP-POOL-ADDON": ["Dog waste scoop", "Pool surface skim"],
}


def execute():
	"""Give the standard items their task lines (spec 056). An item that has any keeps its own, so staff's edits stay.

	Written as child rows: this runs before the migrate adds the custom field to the Item form."""
	for item, tasks in TASKS.items():
		if frappe.db.exists("Item", item) and not visit_tasks.get_item_tasks(item):
			for index, task in enumerate(tasks, start=1):
				frappe.get_doc(
					{
						"doctype": visit_tasks.TASK,
						"parent": item,
						"parenttype": "Item",
						"parentfield": visit_tasks.ITEM_FIELD,
						"idx": index,
						"task": task,
					}
				).db_insert()
	refresh_upcoming_visits()


def refresh_upcoming_visits():
	subscriptions = frappe.get_all(
		"Service Visit",
		filters={"status": "Upcoming", "subscription": ["is", "set"]},
		pluck="subscription",
		distinct=True,
	)
	for subscription in subscriptions:
		visit_tasks.refresh_future_visits(subscription)
