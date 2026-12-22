import frappe
from frappe import _
from frappe.model.document import Document
from frappe.model.naming import make_autoname
from frappe.utils import to_timedelta

from portal.services import visit_changes, visit_hold, visit_tasks, zone_windows
from portal.services.visit_budget import VisitBudget

NEEDS_REASON = ("Skipped", "Rescheduled")
TIME_FIELDS = ("window_start", "window_end", "arrival_time", "finish_time")


class ServiceVisit(Document):
	def autoname(self):
		# Not the doctype's autoname: Frappe would give a deleted visit's number to the next one, and its late
		# clean-up of the deleted visit's links would then remove the new visit's notifications and ToDos
		self.name = make_autoname("SV-.YYYY.-.#####")

	def _set_defaults(self):
		# Frappe v15 gives every empty Time field the time of saving. A blank arrival must stay blank,
		# or an upcoming visit shows as arrived.
		blank = [fieldname for fieldname in TIME_FIELDS if not self.get(fieldname)]
		super()._set_defaults()
		for fieldname in blank:
			self.set(fieldname, None)

	def onload(self):
		"""A held visit is off the lists but still opens by name, so the form has to say it is held (spec 069)."""
		self.set_onload("is_on_hold", bool(visit_hold.get_hold(self)))

	def validate(self):
		self.validate_date_is_fixed()
		self.close_request_when_not_upcoming()
		self.validate_reason()
		self.validate_rescheduled_to()
		if self.is_new():
			zone_windows.copy_to_new_visit(self)
		self.validate_time_order("window_start", "window_end")
		self.validate_time_order("arrival_time", "finish_time")
		self.validate_crew()
		VisitBudget(self).apply()
		visit_tasks.fill(self)

	def on_update(self):
		if self.flags.closed_request:
			visit_changes.close_request(self, self.flags.closed_request)

	def on_trash(self):
		# The visit is the record of what was planned and done: only a new one nobody has touched may go (spec 056)
		if self.has_activity:
			frappe.throw(
				_("A visit with activity cannot be deleted. Mark it Skipped or Rescheduled instead."),
				frappe.ValidationError,
			)

	@property
	def has_activity(self) -> bool:
		return bool(
			self.status != "Upcoming"
			or self.customer_request
			or self.arrival_time
			or self.finish_time
			or self.before_photo
			or self.after_photo
			or any(member.actual_hours for member in self.crew)
			or frappe.db.exists("Service Visit", {"rescheduled_to": self.name})
		)

	def validate_date_is_fixed(self):
		if not self.is_new() and self.has_value_changed("scheduled_date"):
			frappe.throw(
				_(
					"A visit's date cannot change. Use Reschedule: the visit is marked Rescheduled and a new one is made."
				)
			)

	def close_request_when_not_upcoming(self):
		"""A request to move a visit is open only while the visit is Upcoming (spec 045 Decision 11). Staff skipping,
		completing or moving it by hand answer it; the asked date and note stay for history."""
		if self.customer_request == visit_changes.REQUESTED and self.status != "Upcoming":
			self.customer_request = None
			self.flags.closed_request = self.status

	def validate_reason(self):
		if self.status in NEEDS_REASON and not (self.reason or "").strip():
			frappe.throw(_("A {0} visit needs a reason.").format(_(self.status).lower()))

	def validate_rescheduled_to(self):
		if self.status != "Rescheduled":
			self.rescheduled_to = None
			return
		if not self.rescheduled_to:
			frappe.throw(_("A rescheduled visit needs the new visit in Rescheduled to."))
		if self.rescheduled_to == self.name:
			frappe.throw(_("A visit cannot be rescheduled to itself."))
		if frappe.db.get_value("Service Visit", self.rescheduled_to, "customer") != self.customer:
			frappe.throw(_("The new visit must be for the same customer."))

	def validate_time_order(self, start_field, end_field):
		start, end = self.get(start_field), self.get(end_field)
		if start and end and to_timedelta(end) <= to_timedelta(start):
			frappe.throw(
				_("{0} must be after {1}.").format(
					_(self.meta.get_label(end_field)), _(self.meta.get_label(start_field))
				)
			)

	def validate_crew(self):
		employees = [member.employee for member in self.crew]
		if len(employees) != len(set(employees)):
			frappe.throw(_("Each employee can be on the crew once."))
