import json

from frappe.model.document import Document

from portal.services import waitlist, zone_windows
from portal.services.lawn_shapes import get_valid_shape


class RouteZone(Document):
	def _set_defaults(self):
		# Frappe v15 gives every empty Time field the time of saving, and a window is a promise to customers.
		# Only a new zone with no window at all gets the usual morning one (spec 072)
		missing = [field for field in zone_windows.ZONE_FIELDS if not self.get(field)]
		super()._set_defaults()
		for field in missing:
			self.set(field, None)
		if self.is_new() and len(missing) == len(zone_windows.ZONE_FIELDS):
			self.update(dict(zip(zone_windows.ZONE_FIELDS, zone_windows.NEW_ZONE_WINDOW, strict=True)))

	def validate(self):
		zone_windows.validate_zone_window(self)
		# The boundary is drawn with the measuring engine, so it is checked like one lawn shape
		if self.boundary:
			path = get_valid_shape({"type": "grass", "path": json.loads(self.boundary)})["path"]
			self.boundary = json.dumps(path)

	def on_update(self):
		waitlist.alert_zone(self)
		if any(self.has_value_changed(field) for field in zone_windows.ZONE_FIELDS):
			zone_windows.fill_upcoming_visits(self)
