import frappe

from portal.services.front_image import queue_front_image


def execute():
	"""Existing properties without a photo get a front image (spec 023). Safe to run twice: the job skips an address whose image already matches its location."""
	for name in frappe.get_all("Address", filters={"image": ("in", ("", None))}, pluck="name"):
		queue_front_image(frappe.get_doc("Address", name))
