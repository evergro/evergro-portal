import frappe
from frappe.model.document import Document


class ServiceVisit(Document):
    def before_insert(self):
        # Set default status if not provided
        if not self.status:
            self.status = "Scheduled"

    def validate(self):
        # Validate that required fields are present
        if not self.service_plan:
            frappe.throw("Service Plan is required")

        if not self.customer:
            frappe.throw("Customer is required")

        if not self.service_address:
            frappe.throw("Service Address is required")

        if not self.scheduled_date:
            frappe.throw("Scheduled Date is required")

        # If status is being changed to Completed, ensure required fields are present
        if self.status == "Completed" and not self.scheduled_date:
            frappe.throw("Scheduled Date is required for completed visits")

    def after_insert(self):
        # Update the parent service plan if status changes
        if self.status == "Completed" and self.service_plan:
            plan = frappe.get_doc("Service Plan", self.service_plan)
            # Could update plan next billing date or other metrics

    def before_save(self):
        # Auto-update status based on current date if not manually set
        if not self.status or self.status == "Scheduled":
            if frappe.utils.getdate(self.scheduled_date) < frappe.utils.getdate(frappe.defaults.get_user_default("date")):
                self.status = "Completed"


def get_service_visit_tasks():
    """Get all service visit tasks from the database"""
    return frappe.get_all("Service Visit Task", fields=["name", "task_name", "description"])


def get_skip_reason_codes():
    """Get all skip reason codes"""
    return [
        "Access Blocked",
        "Customer Unavailable",
        "Rain",
        "Public Holiday",
        "Crew Issue",
        "Other"
    ]