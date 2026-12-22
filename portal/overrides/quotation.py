"""ERPNext works a submitted quote's status out again when an order against it is submitted or cancelled, and knows no
way back to Replied: it would say Open, and the follow-ups would start again after the customer answered (spec 068)."""

from erpnext.selling.doctype.quotation.quotation import Quotation

from portal.services.whatsapp import marks


class EvergroQuotation(Quotation):
	def set_status(self, update=False, status=None, update_modified=True):
		was_replied = self.status == "Replied"
		super().set_status(update=update, status=status, update_modified=update_modified)
		if self.get("status") != "Open" or not (was_replied or marks.has_answered(self.name)):
			return
		self.status = "Replied"
		if update:
			self.db_set("status", self.status, update_modified=update_modified)
