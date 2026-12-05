from portal.services import customer_defaults


def execute():
	"""Standard Quotation Terms and Standard Invoice Terms with production's approved text, made when missing, and the
	quotation terms as the Company's default when it has none (spec 046). Existing terms stay. Safe to run twice."""
	customer_defaults.make_standard_terms()
	customer_defaults.fill_company_selling_terms()
