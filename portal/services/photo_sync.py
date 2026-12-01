import frappe

PRIVATE_FILES_PREFIX = "/private/files/"
IMAGE_FIELDS = {"User": "user_image", "Contact": "image", "Customer": "image", "Lead": "image"}


def sync_photo(doc, method=None):
	"""A photo added to a User, Contact, Customer or Lead fills the linked records that have none (spec 015)."""
	field = IMAGE_FIELDS[doc.doctype]
	file_url = doc.get(field)
	if not file_url or not doc.has_value_changed(field):
		return
	spread_photo(doc.doctype, doc.name, file_url)


def spread_photo(doctype: str, name: str, file_url: str) -> None:
	"""Also called by the portal's picture upload, which writes the User with set_value and so runs no hook."""
	for linked_doctype, linked_name in get_linked_records(doctype, name):
		fill_empty_photo(linked_doctype, linked_name, file_url, (doctype, name))


def is_company(customer: str) -> bool:
	return frappe.db.get_value("Customer", customer, "customer_type") == "Company"


def get_linked_records(doctype: str, name: str) -> set[tuple[str, str]]:
	# A business customer's logo goes only to its own people, never further
	if doctype == "Customer" and is_company(name):
		return get_neighbours(doctype, name)
	# A person's photo follows the links, but never into or through a business customer
	found, queue = {(doctype, name)}, [(doctype, name)]
	while queue:
		for record in get_neighbours(*queue.pop()):
			if record in found or (record[0] == "Customer" and is_company(record[1])):
				continue
			found.add(record)
			queue.append(record)
	found.discard((doctype, name))
	return found


def get_neighbours(doctype: str, name: str) -> set[tuple[str, str]]:
	return {(linked_doctype, linked) for linked_doctype, linked in NEIGHBOURS[doctype](name) if linked}


def get_user_links(user: str):
	yield from (("Contact", contact) for contact in frappe.get_all("Contact", {"user": user}, pluck="name"))
	yield from (("Customer", customer) for customer in get_portal_customers(user))


def get_contact_links(contact: str):
	yield "User", frappe.db.get_value("Contact", contact, "user")
	links = frappe.get_all(
		"Dynamic Link",
		filters={"parenttype": "Contact", "parent": contact, "link_doctype": ["in", ["Customer", "Lead"]]},
		fields=["link_doctype", "link_name"],
	)
	yield from ((link.link_doctype, link.link_name) for link in links)


def get_customer_links(customer: str):
	users = frappe.get_all("Portal User", {"parenttype": "Customer", "parent": customer}, pluck="user")
	yield from (("User", user) for user in users)
	yield from (("Contact", contact) for contact in get_linked_contacts("Customer", customer))
	yield "Lead", frappe.db.get_value("Customer", customer, "lead_name")


def get_lead_links(lead: str):
	yield from (
		("Customer", customer) for customer in frappe.get_all("Customer", {"lead_name": lead}, pluck="name")
	)
	yield from (("Contact", contact) for contact in get_linked_contacts("Lead", lead))


NEIGHBOURS = {
	"User": get_user_links,
	"Contact": get_contact_links,
	"Customer": get_customer_links,
	"Lead": get_lead_links,
}


def get_portal_customers(user: str) -> list[str]:
	return frappe.get_all("Portal User", {"parenttype": "Customer", "user": user}, pluck="parent")


def get_linked_contacts(link_doctype: str, link_name: str) -> list[str]:
	return frappe.get_all(
		"Dynamic Link",
		filters={"parenttype": "Contact", "link_doctype": link_doctype, "link_name": link_name},
		pluck="parent",
	)


def fill_empty_photo(doctype: str, name: str, file_url: str, source: tuple[str, str]) -> None:
	field = IMAGE_FIELDS[doctype]
	if frappe.db.get_value(doctype, name, field):
		return
	attach_private_copy(file_url, source, (doctype, name), field)
	# set_value runs no hooks, so this copy does not start another sync
	frappe.db.set_value(doctype, name, field, file_url, update_modified=False)


def attach_private_copy(file_url: str, source: tuple[str, str], target: tuple[str, str], field: str) -> None:
	"""A private photo is only served for the record it is attached to, so the target gets its own File row."""
	if not file_url.startswith(PRIVATE_FILES_PREFIX):
		return
	target_doctype, target_name = target
	if frappe.db.exists(
		"File", {"file_url": file_url, "attached_to_doctype": target_doctype, "attached_to_name": target_name}
	):
		return
	original = frappe.db.get_value(
		"File",
		{"file_url": file_url, "attached_to_doctype": source[0], "attached_to_name": source[1]},
		"file_name",
	)
	frappe.get_doc(
		{
			"doctype": "File",
			"file_name": original or file_url.rsplit("/", 1)[-1],
			"file_url": file_url,
			"is_private": 1,
			"attached_to_doctype": target_doctype,
			"attached_to_name": target_name,
			"attached_to_field": field,
		}
	).insert(ignore_permissions=True)
