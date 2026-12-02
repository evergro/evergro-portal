import json

from frappe.model.document import Document

from portal.services import waitlist
from portal.services.lawn_shapes import get_valid_shape


class RouteZone(Document):
	def validate(self):
		# The boundary is drawn with the measuring engine, so it is checked like one lawn shape
		if self.boundary:
			path = get_valid_shape({"type": "grass", "path": json.loads(self.boundary)})["path"]
			self.boundary = json.dumps(path)

	def on_update(self):
		waitlist.alert_zone(self)
