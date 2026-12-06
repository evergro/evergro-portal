no_cache = 1


def get_context(context):
	context.http_status_code = 404
	context.is_error_page = True
	context.title = "Page Not Found"
	context.description = "That page is not on the Evergro Landscapers website. Look through our services and blog, or get a free estimate for your lawn or garden in Gauteng."
