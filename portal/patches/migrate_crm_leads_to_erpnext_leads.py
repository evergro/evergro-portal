from portal.services import crm_lead_migration


def execute():
	"""Copy every CRM Lead to an ERPNext Lead with its notes, links and customer (spec 062). CRM is left as it was.
	Safe to run twice: a CRM Lead already copied is only re-linked."""
	counts = crm_lead_migration.migrate()
	print("migrate_crm_leads_to_erpnext_leads:", dict(sorted(counts.items())))
