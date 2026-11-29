import frappe

from portal.services.serializers import serialize_payment_card

AUTHORIZATION = "Paystack Customer Authorization"
# Never authorization_code: it charges the card, so it stays inside frappe_paystack.
CARD_FIELDS = ["brand", "card_type", "last4", "exp_month", "exp_year"]


def get_payment_method(customer: str) -> dict | None:
	"""The customer's one card: the default active card, else the newest active one."""
	cards = frappe.get_all(
		AUTHORIZATION,
		filters={"customer": customer, "active": 1},
		fields=CARD_FIELDS,
		order_by="custom_default desc, creation desc",
		limit=1,
	)
	return serialize_payment_card(cards[0]) if cards else None
