"""Pages that were on the old WordPress site and are gone for good answer 410, not 404 (spec 058).

A 410 tells Google to drop the address, where a 404 makes it keep checking. Nothing replaces these pages: the estimate
form is the standard offer, and the shop, cart, checkout and account pages were WooCommerce leftovers."""

from frappe.website.page_renderers.template_page import TemplatePage

GONE_PAGE = "gone"
GONE_ROUTES = ("estimate", "welcome", "shop", "cart", "checkout", "my-account", "customer-cabinet")


class GoneRenderer(TemplatePage):
	def __init__(self, path, http_status_code=None):
		self.requested_route = path.strip("/")
		super().__init__(GONE_PAGE, 410)

	def can_render(self):
		return self.requested_route in GONE_ROUTES
