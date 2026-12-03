import hashlib

from frappe.model.document import Document


class WebPushSubscription(Document):
	def autoname(self):
		# One browser is one row: its endpoint is unique, but longer than a name may be
		self.name = get_name(self.endpoint)


def get_name(endpoint: str) -> str:
	return hashlib.sha256(endpoint.encode()).hexdigest()[:32]
