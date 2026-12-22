import frappe
from erpnext.stock.doctype.item_price.item_price import ItemPrice
from frappe import _
from frappe.query_builder import DocType
from frappe.query_builder.functions import Cast_
from frappe.utils import add_months, flt, get_fullname, nowdate

from portal.services import package_options, package_price, price_guard

price_guard.apply()


class EvergroItemPrice(ItemPrice):
	def validate(self):
		super().validate()
		if self.is_customer_package_price and not self.flags.from_portal:
			self.mark_as_custom()

	@property
	def is_customer_package_price(self) -> bool:
		return bool(self.customer) and package_options.is_sold_item(self.item_code)

	def mark_as_custom(self) -> None:
		"""A price typed in Desk is a hand price, and its parts follow it, so discounts and visit hours stay right."""
		before = self.get_doc_before_save()
		if before and flt(before.price_list_rate) == flt(self.price_list_rate):
			return
		# GreenCare keeps its amount; the rest of a changed price is visit work
		extra = flt(before.price_list_rate) - flt(before.custom_visit_amount) if before else 0
		if not before and flt(self.custom_visit_amount):
			extra = flt(self.price_list_rate) - flt(self.custom_visit_amount)
		visit_amount = flt(flt(self.price_list_rate) - extra, 2)
		if visit_amount <= 0:
			frappe.throw(_("The price is less than the GreenCare inside it."))
		self.custom_visit_amount = self.custom_referral_base = visit_amount
		self.custom_price_source = package_price.CUSTOM
		self.custom_reason = self.custom_reason or _("Changed in Desk by {0}").format(
			get_fullname(frappe.session.user)
		)
		self.custom_review_date = add_months(nowdate(), package_price.REVIEW_MONTHS)

	def get_duplicate_price_query(self):
		"""ERPNext allows one price of an item a day for each customer. A customer with two properties on the same
		package holds one for each, so the property is part of what makes a price a duplicate (spec 070)."""
		price = DocType("Item Price")
		condition = self.get_match_condition(
			price.custom_property, Cast_(price.custom_property, "varchar") == ""
		)
		return super().get_duplicate_price_query().where(condition)
