from erpnext.stock.doctype.item_price.item_price import ItemPrice
from frappe.query_builder import DocType
from frappe.query_builder.functions import Cast_

from portal.services import price_guard

price_guard.apply()


class EvergroItemPrice(ItemPrice):
	def get_duplicate_price_query(self):
		"""ERPNext allows one price of an item a day for each customer. A customer with two properties on the same
		package holds one for each, so the property is part of what makes a price a duplicate (spec 070)."""
		price = DocType("Item Price")
		condition = self.get_match_condition(
			price.custom_property, Cast_(price.custom_property, "varchar") == ""
		)
		return super().get_duplicate_price_query().where(condition)
