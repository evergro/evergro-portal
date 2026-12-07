from portal.services import package_update


def execute():
	"""Package names, contents and tasks, and GreenCare as fertilization and lawn weed control (spec 060). Safe to run twice."""
	package_update.refresh_package_contents()
	package_update.set_add_on_descriptions()
	package_update.refresh_visit_tasks()
	package_update.rename_unused_plans()
	package_update.rename_unused_greencare_plans()
