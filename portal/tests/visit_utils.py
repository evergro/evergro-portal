import frappe
from frappe.utils import add_days, nowdate

COMPANY = "Evergro"


def make_service_item(item_code: str, target_rate: float | None = None) -> str:
	if not frappe.db.exists("Item", item_code):
		frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": item_code,
				"item_name": item_code,
				"item_group": frappe.db.get_value("Item Group", {"is_group": 0}),
				"stock_uom": "Nos",
				"is_stock_item": 0,
			}
		).insert(ignore_permissions=True)
	frappe.db.set_value("Item", item_code, "custom_target_hourly_rate", target_rate or 0)
	return item_code


def make_plan(plan_name: str, item_code: str, monthly_cost: float, visits_per_month: int = 4) -> str:
	if not frappe.db.exists("Subscription Plan", plan_name):
		frappe.get_doc(
			{
				"doctype": "Subscription Plan",
				"plan_name": plan_name,
				"item": item_code,
				"price_determination": "Fixed Rate",
				"cost": monthly_cost,
				"currency": "ZAR",
				"billing_interval": "Month",
				"billing_interval_count": 1,
				"custom_visits_per_month": visits_per_month,
			}
		).insert(ignore_permissions=True)
	return plan_name


def make_subscription(customer: str, plan: str, qty: int = 1, service_address: str | None = None) -> str:
	subscription = frappe.get_doc(
		{
			"doctype": "Subscription",
			"party_type": "Customer",
			"party": customer,
			"company": COMPANY,
			# In the future, so no invoice is made while testing
			"start_date": add_days(nowdate(), 60),
			"plans": [{"plan": plan, "qty": qty}],
			"custom_service_address": service_address,
		}
	)
	subscription.insert(ignore_permissions=True)
	return subscription.name


def make_employee(first_name: str) -> str:
	existing = frappe.db.get_value("Employee", {"first_name": first_name, "company": COMPANY})
	if existing:
		return existing
	return (
		frappe.get_doc(
			{
				"doctype": "Employee",
				"first_name": first_name,
				"company": COMPANY,
				"gender": frappe.db.get_value("Gender", {}) or "Male",
				"date_of_birth": "1990-01-01",
				"date_of_joining": "2020-01-01",
			}
		)
		.insert(ignore_permissions=True)
		.name
	)


def make_address(customer: str, line: str = "24 Jacaranda Lane", address_type: str = "Billing") -> str:
	address = frappe.get_doc(
		{
			"doctype": "Address",
			"address_title": customer,
			"address_type": address_type,
			"address_line1": line,
			"city": "Johannesburg",
			"country": "South Africa",
			"links": [{"link_doctype": "Customer", "link_name": customer}],
		}
	)
	address.insert(ignore_permissions=True)
	return address.name


def make_visit(customer: str, address: str, **values) -> "frappe.model.document.Document":
	visit = frappe.get_doc(
		{
			"doctype": "Service Visit",
			"customer": customer,
			"address": address,
			"scheduled_date": nowdate(),
			**values,
		}
	)
	visit.insert(ignore_permissions=True)
	return visit
