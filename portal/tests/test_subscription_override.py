import frappe
from frappe.tests.utils import FrappeTestCase

from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_plan, make_service_item, make_subscription


class TestSubscriptionCancel(FrappeTestCase):
	def test_an_active_subscription_can_be_cancelled(self):
		# ERPNext v15 compared today's date as text with a date here and failed with a TypeError
		customer = make_customer_with_login("subscription-cancel@example.com", "Subscription Cancel")
		make_service_item("Test Cancel Lawn")
		plan = make_plan("Test Cancel Lawn R800", "Test Cancel Lawn", monthly_cost=800)
		subscription = frappe.get_doc("Subscription", make_subscription(customer, plan))
		subscription.reload()
		self.assertEqual(subscription.status, "Active")
		subscription.cancel_subscription()
		subscription.reload()
		self.assertEqual(subscription.status, "Cancelled")
		self.assertEqual(str(subscription.cancelation_date), frappe.utils.nowdate())
