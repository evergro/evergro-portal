"""One-time clean-up of test data on a *.local dev site (spec 057 Phase 1).

`plan()` lists what would go and writes it to wipe.md. `run()` deletes it.
The app itself never deletes visits or invoices; this script is allowed to, on dev only.
"""

import re
from pathlib import Path

import frappe

OUTPUT_FILE = Path("~/frappe-bench/.claude/walkthrough/2026-12-06/wipe.md").expanduser()
TEST_NAME = re.compile(
	r"E2E|Demo|\(test\)|_Test|Card Update|Password Customer|Checkout|Handcheck|Phase1|Gomolemo|"
	r"Ntando|Thandi|Guide|Lindiwe|test friend",
	re.IGNORECASE,
)
# Kept on purpose: not clearly test data (owner's family address, not named in the request).
KEPT_CUSTOMERS = ("NM0432GE",)
KEPT_USERS = ("Administrator", "Guest", "ncedomazibuko6@gmail.com", "walkthrough-staff@example.com")
TEST_USER_PATTERN = re.compile(r"example\.com$|^e2e|gomolemomsayi|ntandomazibuko", re.IGNORECASE)
# Cancelled and deleted in this order: children of a document before the document it points at.
SUBMITTED_ORDER = ("Payment Request", "Payment Entry", "Dunning", "Sales Invoice", "Sales Order", "Quotation")


def get_test_customers() -> list[str]:
	customers = frappe.get_all("Customer", fields=["name", "customer_name"])
	unknown = [
		c.name
		for c in customers
		if c.name not in KEPT_CUSTOMERS and not TEST_NAME.search(c.customer_name + c.name)
	]
	if unknown:
		frappe.throw(f"These customers do not look like test data, check them first: {unknown}")
	return [c.name for c in customers if c.name not in KEPT_CUSTOMERS]


def get_test_users() -> list[str]:
	return [
		u for u in frappe.get_all("User", pluck="name") if u not in KEPT_USERS and TEST_USER_PATTERN.search(u)
	]


def get_test_leads() -> list[str]:
	return [
		lead.name
		for lead in frappe.get_all("Lead", fields=["name", "lead_name", "customer"])
		if lead.name.startswith("_T-Lead")
		or "(test)" in (lead.lead_name or "")
		or lead.customer in get_test_customers()
	]


def get_documents(customers: list[str]) -> dict[str, list[str]]:
	by_party = {
		"Payment Request": "party",
		"Payment Entry": "party",
		"Quotation": "party_name",
		"Opportunity": "party_name",
	}
	by_customer = (
		"Dunning",
		"Sales Invoice",
		"Sales Order",
		"Service Visit",
		"Paystack Customer Authorization",
		"Customer Notification Setting",
	)
	found = {
		doctype: frappe.get_all(doctype, filters={field: ("in", customers)}, pluck="name")
		for doctype, field in by_party.items()
	}
	found.update(
		{
			doctype: frappe.get_all(doctype, filters={"customer": ("in", customers)}, pluck="name")
			for doctype in by_customer
		}
	)
	found["Subscription"] = frappe.get_all("Subscription", filters={"party": ("in", customers)}, pluck="name")
	found["Customer Referral"] = frappe.get_all(
		"Customer Referral",
		or_filters={"referrer": ("in", customers), "referred_customer": ("in", customers)},
		pluck="name",
	)
	return found


def get_linked(parent_doctypes: tuple[str, ...], link_doctype: str, names: list[str]) -> list[str]:
	return frappe.get_all(
		"Dynamic Link",
		filters={
			"link_doctype": link_doctype,
			"link_name": ("in", names),
			"parenttype": ("in", parent_doctypes),
		},
		pluck="parent",
	)


def plan() -> dict:
	customers = get_test_customers()
	documents = get_documents(customers)
	documents["Customer"] = customers
	documents["Lead"] = get_test_leads()
	documents["User"] = get_test_users()
	documents["Address"] = list(set(get_linked(("Address",), "Customer", customers)))
	documents["Contact"] = list(set(get_linked(("Contact",), "Customer", customers)))
	lines = ["# Wipe plan, evergro.local, 2026-12-06", "", "| Class | Count |", "| :--- | ---: |"]
	lines += [f"| {doctype} | {len(names)} |" for doctype, names in documents.items()]
	lines += [
		"",
		f"Kept customers: {', '.join(KEPT_CUSTOMERS)} (Ncedo Mazibuko, not clearly test data).",
		f"Kept users: {', '.join(KEPT_USERS)}.",
		"",
	]
	lines += [
		"Also removed with them: GL and Payment Ledger rows of the deleted vouchers, Comments, Versions, ToDos, Files, Communications, Notification Logs, Email Queue rows, Integration Requests, Paystack logs, Doc Shares and Share Keys that point at them.",
		"",
	]
	OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
	OUTPUT_FILE.write_text("\n".join(lines) + "\n")
	print("\n".join(lines))
	return documents


def remove_document(doctype: str, name: str) -> None:
	if not frappe.db.exists(doctype, name):
		return
	if frappe.get_meta(doctype).is_submittable:
		doc = frappe.get_doc(doctype, name)
		if doc.docstatus == 1:
			cancel_or_flag(doc)
	frappe.delete_doc(doctype, name, force=True, ignore_permissions=True, delete_permanently=True)
	# One document at a time: a failed cancel rolls back only its own document
	frappe.db.commit()


def cancel_or_flag(doc) -> None:
	doc.flags.ignore_permissions = True
	doc.flags.ignore_links = True
	try:
		doc.cancel()
	except Exception as error:
		print(f"cancel failed for {doc.doctype} {doc.name}, flagged cancelled instead: {str(error)[:100]}")
		frappe.db.rollback()
		# The ledger rows go with the voucher below; this only lets the delete through.
		frappe.db.set_value(doc.doctype, doc.name, "docstatus", 2, update_modified=False)


def remove_paystack_logs(documents: dict[str, list[str]]) -> None:
	linked = documents["Sales Invoice"] + documents["Sales Order"] + documents["Quotation"]
	logs = frappe.get_all(
		"Paystack Payment Log",
		or_filters={
			"payment_request": ("in", documents["Payment Request"]),
			"linked_docname": ("in", linked),
			"customer_authorization": ("in", documents["Paystack Customer Authorization"]),
		},
		pluck="name",
	)
	frappe.db.delete("Paystack Reconciliation Log", {"payment_log": ("in", logs)})
	frappe.db.delete("Paystack Payment Log", {"name": ("in", logs)})


def unlink_call_logs(customers: list[str], leads: list[str], contacts: list[str]) -> None:
	# Call Logs are telephony records, not test data: they stay, without the link to a removed record.
	for link_doctype, names in (("Customer", customers), ("Lead", leads), ("Contact", contacts)):
		frappe.db.delete(
			"Dynamic Link",
			{"parenttype": "Call Log", "link_doctype": link_doctype, "link_name": ("in", names)},
		)
	lead_contacts = get_linked(("Contact",), "Lead", leads)
	frappe.db.delete(
		"Dynamic Link",
		{"parenttype": "Call Log", "link_doctype": "Contact", "link_name": ("in", lead_contacts)},
	)
	frappe.db.set_value("Call Log", {"customer": ("in", customers)}, "customer", None)
	frappe.db.commit()


def remove_visits(names: list[str]) -> None:
	# SQL on purpose: the Service Visit controller refuses to delete a visit with activity (spec 056).
	for table in ("Service Visit Task", "Service Visit Crew Member"):
		frappe.db.delete(table, {"parent": ("in", names)})
	frappe.db.delete("Service Visit", {"name": ("in", names)})


def remove_leftovers(removed: dict[str, list[str]]) -> None:
	for doctype, names in removed.items():
		if not names:
			continue
		for table, doctype_field, name_field in (
			("Comment", "reference_doctype", "reference_name"),
			("Version", "ref_doctype", "docname"),
			("ToDo", "reference_type", "reference_name"),
			("Communication", "reference_doctype", "reference_name"),
			("Notification Log", "document_type", "document_name"),
			("Email Queue", "reference_doctype", "reference_name"),
			("Integration Request", "reference_doctype", "reference_docname"),
			("DocShare", "share_doctype", "share_name"),
			("Document Share Key", "reference_doctype", "reference_docname"),
			("Activity Log", "reference_doctype", "reference_name"),
			("Access Log", "reference_document", "reference_document"),
		):
			if doctype_field == name_field:
				continue
			frappe.db.delete(table, {doctype_field: doctype, name_field: ("in", names)})
		for ledger in ("GL Entry", "Payment Ledger Entry"):
			frappe.db.delete(ledger, {"voucher_type": doctype, "voucher_no": ("in", names)})
		remove_files_of(doctype, names)


def remove_files_of(doctype: str, names: list[str]) -> None:
	for file_name in frappe.get_all(
		"File", filters={"attached_to_doctype": doctype, "attached_to_name": ("in", names)}, pluck="name"
	):
		frappe.delete_doc("File", file_name, force=True, ignore_permissions=True)


def run() -> None:
	documents = plan()
	customers = documents["Customer"]
	remove_paystack_logs(documents)
	for doctype in SUBMITTED_ORDER:
		for name in documents.get(doctype, []):
			remove_document(doctype, name)
		frappe.db.commit()
	for doctype in (
		"Subscription",
		"Opportunity",
		"Customer Referral",
		"Paystack Customer Authorization",
		"Customer Notification Setting",
	):
		for name in documents.get(doctype, []):
			remove_document(doctype, name)
	remove_visits(documents["Service Visit"])
	unlink_call_logs(customers, documents["Lead"], documents["Contact"])
	for lead in documents["Lead"]:
		remove_document("Lead", lead)
	for doctype in ("Address", "Contact"):
		for name in documents[doctype]:
			remove_document(doctype, name)
	for name in customers:
		remove_document("Customer", name)
	for user in documents["User"]:
		remove_document("User", user)
	remove_leftovers(documents)
	frappe.db.commit()
