import frappe
from erpnext.utilities.product import get_price
from frappe import _
from frappe.utils import flt, to_timedelta

from portal.services import package_options, package_price, pricing
from portal.services.offer_pricing import ADD_ON_GROUP, PACKAGE_GROUP

ITEM_RATE_FIELD = "custom_target_hourly_rate"
COMPANY_RATE_FIELD = "custom_default_target_hourly_rate"
VISITS_FIELD = "custom_visits_per_month"


def validate_visits_per_month(plan, method=None) -> None:
	# Frappe's required check lets 0 through, and 0 visits a month means neither a budget nor a frequency
	if (plan.get(VISITS_FIELD) or 0) < 1:
		frappe.throw(
			_("Set Visits per month ({0}) on Subscription Plan {1}. Weekly is 4.").format(
				VISITS_FIELD, plan.name
			)
		)


def get_package_plan(rows: list):
	"""The plan of an offer package (spec 028 Decision 12), if the subscription has one."""
	return next(
		(
			plan
			for _row, plan in rows
			if frappe.db.get_value("Item", plan.item, "item_group") == PACKAGE_GROUP
		),
		None,
	)


def get_only_service(rows: list) -> str | None:
	"""The one item the subscription's visits are for: add-ons come on top of it, so they do not count."""
	items = {plan.item for _row, plan in rows}
	services = {item for item in items if frappe.db.get_value("Item", item, "item_group") != ADD_ON_GROUP}
	candidates = services or items
	return candidates.pop() if len(candidates) == 1 else None


class VisitBudget:
	"""Budgeted and actual man-hours for one Service Visit. The crew app uses it too, so both get the same numbers."""

	def __init__(self, visit):
		self.visit = visit

	def apply(self) -> None:
		if self.is_snapshot_stale:
			self.set_snapshot()
		self.set_crew_hours()
		self.set_efficiency()

	@property
	def is_snapshot_stale(self) -> bool:
		# Revenue and rate are copied once, so a later price or rate change does not rewrite past visits
		visit = self.visit
		if not visit.target_rate:
			return True
		# Before has_value_changed, which is true for every field of a new document
		if visit.is_new():
			return not visit.flags.keeps_budget
		return visit.has_value_changed("subscription") or visit.has_value_changed("service")

	def set_snapshot(self) -> None:
		visit = self.visit
		if not visit.subscription:
			visit.visit_revenue = visit.target_rate = visit.budgeted_hours = None
			return
		plan_rows = self.get_plan_rows()
		if not self.is_priced(plan_rows):
			# The visit is still made. With no rate saved, the next save works the budget out once the price exists
			visit.visit_revenue = visit.target_rate = visit.budgeted_hours = None
			package_price.log_missing(visit.subscription, "The visit budget was")
			return
		visit.visit_revenue = sum(self.get_revenue_per_visit(row) for row in plan_rows)
		visit.target_rate = self.get_target_rate()
		visit.budgeted_hours = flt(visit.visit_revenue / visit.target_rate, 2)

	def is_priced(self, plan_rows: list) -> bool:
		return package_price.is_subscription_priced(
			self.subscription, self.visit.scheduled_date, [{"plan": plan.name} for _row, plan in plan_rows]
		)

	def get_plan_rows(self) -> list:
		visit = self.visit
		subscription = self.subscription = frappe.get_doc("Subscription", visit.subscription)
		if subscription.party_type != "Customer" or subscription.party != visit.customer:
			frappe.throw(
				_("Subscription {0} is not for customer {1}.").format(visit.subscription, visit.customer)
			)
		rows = [(row, frappe.get_doc("Subscription Plan", row.plan)) for row in subscription.plans]
		package = get_package_plan(rows)
		if package and visit.service in (None, "", package.item):
			# A package's visit earns every line billed at its frequency; GreenCare (once a month) is not this visit
			visit.service = package.item
			return [(row, plan) for row, plan in rows if plan.get(VISITS_FIELD) == package.get(VISITS_FIELD)]
		visit.service = visit.service or get_only_service(rows)
		matching = [(row, plan) for row, plan in rows if plan.item == visit.service]
		if not matching:
			frappe.throw(
				_("Subscription {0} has no plan for the service {1}.").format(
					visit.subscription, visit.service
				)
			)
		return matching

	def get_revenue_per_visit(self, row_and_plan) -> float:
		row, plan = row_and_plan
		# A yearly plan's row is a month's quantity too (spec 043 Decision 14), and a weekly one's is one visit (spec 076)
		is_per_visit = plan.billing_interval == "Week"
		if not is_per_visit and (
			plan.billing_interval not in ("Month", "Year") or plan.billing_interval_count != 1
		):
			frappe.throw(
				_("Subscription Plan {0} must bill every month to budget visit hours.").format(plan.name)
			)
		is_sold = package_options.is_sold_item(plan.item)
		visits_per_month = 1 if is_per_visit and not is_sold else plan.get(VISITS_FIELD)
		if not visits_per_month or visits_per_month < 1:
			frappe.throw(
				_("Set Visits per month ({0}) on Subscription Plan {1}.").format(VISITS_FIELD, plan.name)
			)
		if is_sold:
			# GreenCare is inside the one price and is not this visit's work (spec 070 Decision 10)
			price = package_price.get(
				plan.item,
				self.subscription.party,
				self.subscription.get("custom_service_address"),
				self.visit.scheduled_date,
			)
			return flt(price.custom_visit_amount) * flt(row.qty) / visits_per_month
		# A Monthly Rate plan's cost is already the price for one month
		if plan.price_determination == "Monthly Rate":
			rate = flt(plan.cost)
		else:
			rate = pricing.get_plan_rate(plan.name, self.visit.scheduled_date, self.subscription.party)
			if rate is None:
				rate = self.get_erpnext_rate(plan, row.qty)
		return rate * flt(row.qty) / visits_per_month

	def get_erpnext_rate(self, plan, quantity) -> float:
		"""ERPNext's `get_plan_rate` without its read check on the person saving: a Dispatcher who saves a visit may not
		read Subscription Plans, and the budget is the server's own sum."""
		if plan.price_determination == "Fixed Rate":
			return flt(plan.cost)
		customer_group = frappe.db.get_value("Customer", self.visit.customer, "customer_group")
		price = get_price(plan.item, plan.price_list, customer_group, company=None, qty=quantity)
		return flt(price.price_list_rate) if price else 0

	def get_target_rate(self) -> float:
		# A sold Item without a rate of its own takes its package's
		items = (self.visit.service, package_options.get_definition(self.visit.service))
		rates = (flt(frappe.db.get_value("Item", item, ITEM_RATE_FIELD)) for item in items)
		rate = next((rate for rate in rates if rate), 0)
		if not rate:
			company = frappe.defaults.get_global_default("company")
			rate = flt(frappe.db.get_value("Company", company, COMPANY_RATE_FIELD)) if company else 0
		if not rate:
			frappe.throw(
				_("Set a target rate per man-hour on Item {0} ({1}) or on the default Company ({2}).").format(
					self.visit.service, ITEM_RATE_FIELD, COMPANY_RATE_FIELD
				)
			)
		return rate

	def set_crew_hours(self) -> None:
		crew = self.visit.crew
		budgeted = flt(self.visit.budgeted_hours)
		for member in crew:
			member.allocated_hours = flt(budgeted / len(crew), 2) if budgeted else None

	@property
	def hours_on_site(self) -> float:
		visit = self.visit
		if not (visit.arrival_time and visit.finish_time):
			return 0
		on_site = to_timedelta(visit.finish_time) - to_timedelta(visit.arrival_time)
		return flt(on_site.total_seconds() / 3600, 2)

	def set_efficiency(self) -> None:
		visit = self.visit
		actual = sum(flt(member.actual_hours) or self.hours_on_site for member in visit.crew)
		visit.actual_man_hours = flt(actual, 2) or None
		has_both = bool(actual and visit.budgeted_hours)
		visit.hours_variance = flt(visit.budgeted_hours - actual, 2) if has_both else None
		visit.revenue_per_man_hour = (
			flt(visit.visit_revenue / actual, 2) if actual and visit.visit_revenue else None
		)
