import frappe
from frappe.model.document import Document


class ServicePlan(Document):
    def before_insert(self):
        # Set default status if not provided
        if not self.status:
            self.status = "Active"

    def validate(self):
        # Validate that service_item is valid
        if self.service_item:
            service_item = frappe.get_doc("Item", self.service_item)
            if not service_item.re chargeable:
                frappe.throw("Service item must be a chargeable item")

    def after_insert(self):
        # Create initial service visit based on frequency
        create_next_visit(self.name)


def create_next_visit(plan_name):
    """Create the next service visit based on the plan's frequency"""
    plan = frappe.get_doc("Service Plan", plan_name)

    # Calculate next scheduled date based on frequency
    import datetime
    today = datetime.datetime.today()

    if plan.frequency == "Weekly":
        next_date = today + datetime.timedelta(weeks=1)
    elif plan.frequency == "Bi-Weekly":
        next_date = today + datetime.timedelta(weeks=2)
    elif plan.frequency == "Monthly":
        next_date = today + datetime.timedelta(days=30)
    else:
        next_date = today + datetime.timedelta(days=7)  # default to weekly

    # Create service visit
    visit = frappe.get_doc({
        "doctype": "Service Visit",
        "service_plan": plan.name,
        "customer": plan.customer,
        "service_address": plan.service_address,
        "scheduled_date": next_date.strftime("%Y-%m-%d"),
        "status": "Scheduled",
    })
    visit.insert(ignore_permissions=True)