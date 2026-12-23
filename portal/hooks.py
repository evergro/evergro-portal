app_name = "portal"
app_title = "Portal"
app_publisher = "Evergro Digital"
app_description = "Customer and Employee portal for Evergro Landscapers"
app_email = "hello@digital.evergro.co.za"
app_license = "Proprietary"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "portal",
# 		"logo": "/assets/portal/logo.png",
# 		"title": "Portal",
# 		"route": "/portal",
# 		"has_permission": "portal.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/portal/css/portal.css"
# WordPress leftovers in the browser fill localStorage, which breaks the desk list statuses
app_include_js = "/assets/portal/js/clear_wordpress_storage.js"

# include js, css files in header of web template
# The landing page's own styles on every Frappe-rendered public page, so the blog and Web Pages match it (spec 058)
web_include_css = [
	"/assets/portal/css/brand.css",
	"/assets/portal/css/site.css",
	"/assets/portal/css/site_pages.css",
]
# Contact details, canonical link and structured data for every public page (spec 058)
update_website_context = ["portal.website.context.update_context"]
# web_include_js = "/assets/portal/js/portal.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "portal/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# Staff see the pin and the lawn outline on the Address form (spec 019, phase 3)
doctype_js = {
	"Address": ["public/js/address.js", "public/js/quick_quote.js"],
	"Customer": "public/js/quick_quote.js",
	"Lead": "public/js/quick_quote.js",
	"Quotation": "public/js/quotation.js",
	"Subscription": "public/js/subscription.js",
	"ToDo": "public/js/todo.js",
}
doctype_list_js = {"Customer": "public/js/customer_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "portal/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
home_page = "index"

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
# The follow-up emails carry the quote link (spec 035)
jinja = {
	"methods": [
		"portal.services.quote_link.get_quote_link",
		# The shared parts of every customer message (spec 061)
		"portal.services.message_blocks.get_security_line",
		"portal.services.message_blocks.get_button",
		"portal.services.message_blocks.get_button_by_hand",
		"portal.services.message_blocks.get_secondary_button",
		"portal.services.message_blocks.get_heading",
		"portal.services.message_blocks.get_preheader",
		"portal.services.message_blocks.get_summary_box",
		"portal.services.message_blocks.get_summary_lines",
		"portal.services.message_blocks.get_steps",
		"portal.services.message_blocks.get_panel",
		"portal.services.message_blocks.is_visit_hold_on",
		"portal.services.message_blocks.get_visit_day",
		"portal.services.message_blocks.get_log_invoice",
		# What happens after accepting depends on the kind of quote (spec 068)
		"portal.services.quote_link.get_quote_kind",
		"portal.services.review_ask.get_review_panel",
		# The shell around every email and its sender card (spec 068)
		"portal.services.email_shell.get_email_shell",
		"portal.services.email_shell.get_sender_card",
		"portal.services.message_blocks.get_portal_link",
		"portal.services.message_blocks.get_support_phone",
		# One way to write rand, a first name and a day (spec 066)
		"portal.services.message_blocks.get_money",
		"portal.services.message_blocks.get_first_name",
		"portal.services.message_blocks.get_date_text",
		"portal.services.message_blocks.get_place_word",
		"portal.services.quote_follow_up.get_quote_sender",
		"portal.services.message_blocks.get_referral_link",
		"portal.services.message_blocks.get_referral_offer_link",
		# The Google review button for the receipt and the visit-done email (spec 061 brief item 13)
		"portal.services.review_ask.get_review_ask",
		"portal.services.waitlist.get_neighbour_progress",
		# The quote's print format counts what the page counts (spec 061)
		"portal.services.quote_print.get_quote_print_data",
	]
}

# Installation
# ------------

# before_install = "portal.install.before_install"
# after_install = "portal.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "portal.uninstall.before_uninstall"
# after_uninstall = "portal.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "portal.utils.before_app_install"
# after_app_install = "portal.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "portal.utils.before_app_uninstall"
# after_app_uninstall = "portal.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "portal.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["portal.search.awesomebar_results"]

# Permissions
# -----------
# Permissions evaluated in scripted ways
website_route_rules = [
	{"from_route": "/portal/<path:app_path>", "to_route": "portal"},
	{"from_route": "/start/<path:app_path>", "to_route": "portal"},
	# A Campaign's public offer page (spec 024)
	{"from_route": "/offer/<path:app_path>", "to_route": "portal"},
	{"from_route": "/offer", "to_route": "portal"},
	{"from_route": "/start", "to_route": "portal"},
	# Only the bare /promo, which redirects to /offer; frappe_paystack still serves /promo/summer-special (spec 013)
	{"from_route": "/promo", "to_route": "portal"},
	# The page a friend opens from a shared referral link (spec 010, phase 5)
	{"from_route": "/refer/<code>", "to_route": "refer"},
	# A guest opens a quote with its share key (spec 035)
	{"from_route": "/quote/<path:app_path>", "to_route": "portal"},
]
# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# DocType Class
# ---------------
# Override standard doctype classes
# The customer notification kinds (spec 044). Frappe never emails their logs: the customer's settings own email
CUSTOMER_NOTIFICATION_TYPES = [
	"Visit Tomorrow",
	"Visit Done",
	"Visit Moved",
	"Invoice Issued",
	"Payment Received",
	"Member Offer",
	"Referral Added",
	"Referral Active",
	# Spec 049
	"Quote Sent",
	"Card Saved",
	"Payment Failed",
	"Invoice Overdue",
	"Service Paused",
	"Visit Scheduled",
	"Visit Skipped",
	"Visit Change Requested",
	"Visit Day Changed",
	"Plan Started",
	"Plan Changed",
	"Billing Day Changed",
	"Card Expiring",
	"Referral Reward",
	# Spec 050
	"Pre-pay Lapsed",
	# Spec 061 Phase 6: the pause and cancel messages
	"Plan Paused",
	"Plan Resume Reminder",
	"Plan Cancelled",
	"Plan Resumed",
	# Spec 064 Phase 3
	"Sign-up Reminder",
	# Spec 070: a price increase, sent by staff
	"Price Change",
]
# Messages that only carry a WhatsApp: a log of these types is never shown in the bell or emailed
WHATSAPP_ONLY_TYPES = [
	"Welcome",
	"New Login",
	"Password Changed",
	"Waitlist Joined",
	"Area Opened",
	# Spec 068: the WhatsApp quote follow-ups
	"Quote Follow-up Day 1",
	"Quote Follow-up Day 3",
	"Quote Follow-up Day 7",
]
notification_skip_email_types = CUSTOMER_NOTIFICATION_TYPES + WHATSAPP_ONLY_TYPES

fixtures = [
	{
		"doctype": "Custom Field",
		"filters": [
			[
				"name",
				"in",
				[
					"Paystack Customer Authorization-custom_default",
					"Item-custom_target_hourly_rate",
					# Spec 056
					"Item-custom_visit_tasks",
					# Spec 055
					"Item-custom_before_after_section",
					"Item-custom_before_image",
					"Item-custom_before_after_column",
					"Item-custom_after_image",
					"Item-custom_before_after_caption",
					"Company-custom_default_target_hourly_rate",
					"Company-custom_google_review_url",
					"Company-custom_google_place_id",
					"Subscription Plan-custom_visits_per_month",
					"Address-image",
					"Address-custom_access_notes",
					"Subscription-custom_service_address",
					"Customer-custom_billing_day",
					"Customer-custom_billing_day_changed_on",
					"Customer-custom_referral_code",
					# Spec 064
					"Customer-custom_sign_up_unpaid",
					# Spec 061: who a Notification on a Notification Log emails
					"Notification Log-custom_email_to",
					"Notification Log-custom_whatsapp_to",
					"Notification Log-custom_whatsapp_first_name",
					"Notification Log-custom_whatsapp_text",
					"Notification Log-custom_whatsapp_link",
					# Spec 068: the buttons, the PDF and the follow-up's variables
					"Notification Log-custom_whatsapp_button_path",
					"Notification Log-custom_whatsapp_attachment",
					"Notification Log-custom_whatsapp_template",
					"Notification Log-custom_whatsapp_value_3",
					"Notification Log-custom_whatsapp_value_4",
					"Notification Log-custom_whatsapp_value_5",
					"Address-custom_latitude",
					"Address-custom_longitude",
					"Address-custom_lawn_area",
					"Address-custom_area_band",
					"Address-custom_paving_area",
					"Address-custom_lawn_shapes",
					"Address-custom_lawn_verified",
					"Address-custom_lawn_map",
					"Address-custom_route_zone",
					"Subscription-custom_create_service_visits",
					# Spec 061 Phase 6: pause and plan change
					"Subscription-custom_paused_from",
					"Subscription-custom_paused_until",
					"Subscription-custom_pause_confirmed_on",
					"Subscription-custom_pause_reminded_on",
					"Subscription-custom_pending_change",
					"Subscription-custom_pending_change_from",
					"Subscription-custom_discount_section",
					"Subscription-custom_discount_percent",
					"Subscription-custom_discount_column",
					"Subscription-custom_discount_amount",
					"Subscription-custom_move_to_package",
					"Subscription-custom_is_biweekly_in_winter",
					"Quotation-custom_subscription",
					# Spec 062: the CRM Lead a Lead was copied from
					"Lead-custom_crm_lead",
					"Sales Order-custom_prepay_accepted_on",
					"Quotation Item-custom_is_optional",
					"Quotation Item-custom_choice_group",
					"Quotation Item-custom_is_recommended",
					# Spec 070: one customer's dated price for one property
					"Item Price-custom_property",
					"Quotation Item-custom_price_basis",
					"Quotation Item-custom_price_parts",
					"Item Price-custom_price_source",
					"Item Price-custom_visit_amount",
					"Item Price-custom_referral_base",
					"Item Price-custom_extra_item",
					"Item Price-custom_reason",
					"Item Price-custom_review_date",
					"Subscription Plan Detail-custom_first_invoice_discount_percent",
					"Address-custom_property_section",
					"Address-custom_property_column",
					"Address-custom_lawn_map_section",
					"Address-custom_pin_section",
					"Address-custom_pin_column",
					"Customer-custom_portal_section",
					"Customer-custom_portal_column",
					"Customer-custom_portal_users_section",
					"Company-custom_portal_section",
					"Company-custom_portal_column",
					"Company-custom_whatsapp",
					"Campaign-custom_audience",
					"Campaign-custom_terms",
					"Campaign-custom_questions_section",
					"Campaign-custom_questions",
					"Campaign-custom_deals",
					"Address-custom_beds_area",
					"Campaign-custom_offer_section",
					"Campaign-custom_slug",
					"Campaign-custom_start_date",
					"Campaign-custom_end_date",
					"Campaign-custom_offer_column",
					"Campaign-custom_headline",
					"Campaign-custom_offer_text",
					"Campaign-custom_hero_image",
					"Campaign-custom_call_to_action",
					"Campaign-custom_reward_section",
					"Campaign-custom_reward_type",
					"Campaign-custom_reward_value",
					"Campaign-custom_reward_column",
					"Campaign-custom_referral_percent",
					"Campaign-custom_referral_cap",
				],
			]
		],
	},
	# Who owns the visits in the office (spec 072); its reads on standard doctypes are in services/dispatcher.py
	{"doctype": "Role", "filters": [["name", "in", ["Dispatcher"]]]},
	# The kinds of the portal's own notifications: the bell's list and the push read them (spec 044)
	{
		"doctype": "Notification Type",
		"filters": [["name", "in", CUSTOMER_NOTIFICATION_TYPES + WHATSAPP_ONLY_TYPES]],
	},
	# The quote PDF: the recommended plan in the total, the other plans under "Other options" (spec 061)
	{"doctype": "Print Format", "filters": [["name", "in", ["Quotation Plan"]]]},
	# Every new invoice takes the customer's unallocated advances, such as the card check (spec 009, Decision 4)
	{
		"doctype": "Property Setter",
		"filters": [
			[
				"name",
				"in",
				[
					"Sales Invoice-allocate_advances_automatically-default",
					# Address type Service: a garden we look after (spec 041)
					"Address-address_type-options",
					# Address links show the street, suburb and city, not the country (spec 040)
					"Address-main-search_fields",
					# A person outside every zone waits as a Lead with this status (spec 027, 062)
					"Lead-status-options",
					# A new blog post has comments and likes off, so the AI employee's posts attract no spam (spec 058)
					"Blog Post-disable_comments-default",
					"Blog Post-disable_likes-default",
					# The quote PDF counts what the quote page counts (spec 061)
					"Quotation-main-default_print_format",
				],
			]
		],
	},
	# The blog's approval steps (spec 058). Writers hold Blogger, approvers Website Manager; only an approver can publish
	{"doctype": "Workflow State", "filters": [["name", "in", ["In Review", "Published"]]]},
	{
		"doctype": "Workflow Action Master",
		"filters": [["name", "in", ["Send for review", "Approve and publish", "Send back", "Unpublish"]]],
	},
	{"doctype": "Workflow", "filters": [["name", "=", "Blog Post Review"]]},
]
# override_doctype_class = {
# 	"ToDo": "custom_app.overrides.CustomToDo"
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

scheduler_events = {
	"daily": [
		"portal.services.referrals.sync_discounts",
		"portal.services.quote_follow_up.assign_follow_ups",
		# Before the visits are made: a plan change starts the day before its period (spec 061 Phase 6)
		"portal.services.plan_change.apply_due_changes",
		# A plan that is every two weeks in winter changes at the start of its period (spec 076)
		"portal.services.winter_plan.switch_plans",
		"portal.services.visit_schedule.create_visits",
		"portal.services.plan_pause.send_resume_reminders",
		"portal.services.once_off_order.invoice_due_orders",
		# An unpaid Pre-pay order loses its discount (spec 050)
		"portal.services.prepay_expiry.remove_unpaid_discounts",
		"portal.services.setup_guide.refresh",
		# Who bought at the old price after a price increase was submitted (spec 070)
		"portal.services.price_notice.list_late_buyers",
		# A friend who became a paying client, after the referral sync above (spec 044)
		"portal.services.notification_events.send_referrals_active",
		# A running offer for existing clients, once to each who wants promotions (spec 044)
		"portal.services.notification_events.send_member_offers",
		# A card that expires at the end of next month, once (spec 049)
		"portal.services.billing_events.send_cards_expiring",
		# Evergro's Google rating for the public pages, only when a place ID is set (spec 039)
		"portal.services.google_rating.refresh",
	],
	# The visit tomorrow, the evening before, in the site's time zone (spec 044 Decision 15)
	"cron": {
		"0 17 * * *": ["portal.services.notification_events.send_visit_reminders"],
		# The Dispatcher's list of visits nobody has closed (spec 072)
		"30 17 * * *": ["portal.services.visit_reminder.remind"],
		# A held visit whose day has gone is recorded, because the tag goes when they pay (spec 069)
		"55 23 * * *": ["portal.services.visit_hold.record_passed_holds"],
		# Unpaid sign-ups are reminded and cancelled in the morning (spec 064), off until switched on
		"0 9 * * *": ["portal.services.sign_up_chase.chase_unpaid_sign_ups"],
		# The WhatsApp quote follow-ups, in the morning and not at midnight (spec 068)
		"0 10 * * *": ["portal.services.whatsapp.follow_up.send_quote_follow_ups"],
	},
}
# scheduler_events = {
# 	"all": [
# 		"portal.tasks.all"
# 	],
# 	"daily": [
# 		"portal.tasks.daily"
# 	],
# 	"hourly": [
# 		"portal.tasks.hourly"
# 	],
# 	"weekly": [
# 		"portal.tasks.weekly"
# 	],
# 	"monthly": [
# 		"portal.tasks.monthly"
# 	],
# }

# Testing
# -------

# ERPNext's own before_tests puts the root customer group and territory in Selling Settings on whatever site runs the tests;
# this puts the portal's defaults back, so a test run on a dev site no longer breaks sign-ups there
before_tests = "portal.services.customer_defaults.keep_defaults_after_test_setup"

# Overriding Methods
# ------------------------------
#
# The setup guide's steps tick from the data, not from a click in the guide (spec 031 Decision 3)
override_whitelisted_methods = {
	"frappe.desk.desktop.update_onboarding_step": "portal.services.setup_guide.update_onboarding_step",
	# Password Changed email after every reset or change; Frappe has no hook for it (spec 061, lane 5b3)
	"frappe.core.doctype.user.user.update_password": "portal.services.login_security.update_password",
	# A login link takes a customer to the page they asked for
	"frappe.www.login.login_via_key": "portal.services.login_link.login_via_key",
}
# A customer's login from a new device sends the New Login email (spec 061, lane 5b3)
on_login = ["portal.services.login_security.check_new_device"]
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "portal.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "portal.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# ERPNext must not write a customer's price from a quote or invoice (spec 070)
before_request = ["portal.services.price_guard.apply"]
# Customer, quote and offer pages carry a noindex header (spec 058)
after_request = ["portal.website.seo.add_robots_header"]

# Job Events
# ----------
before_job = ["portal.services.price_guard.apply"]
# after_job = ["portal.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"portal.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

after_install = [
	"portal.install.check_shared_doctypes",
	# No "Sent via ERPNext" under a customer's email (spec 068); once, so staff can switch it back on
	"portal.patches.hide_sent_via_footer.execute",
]
after_sync = [
	"portal.services.shipped_records.make_missing_records",
	"portal.services.dispatcher.set_up_permissions",
]
after_migrate = [
	"portal.install.check_shared_doctypes",
	# The Dispatcher's reads on standard doctypes, added once (spec 072)
	"portal.services.dispatcher.set_up_permissions",
	# Notifications and Email Templates, added only when missing: staff's words and switches stay
	"portal.services.shipped_records.make_missing_records",
	# The WhatsApp templates and Notifications, off, added only when missing (spec 061)
	"portal.services.whatsapp.records.make_records",
	# The staff setup guide ticks from the data a migrate may have changed (spec 031)
	"portal.services.setup_guide.refresh",
	# The Raven channel for skip and reschedule requests, made as Administrator when Raven is installed (spec 042)
	"portal.services.visit_change_raven.set_up",
]

# The installable portal's service worker, served from the site root so it controls /portal (spec 036)
page_renderer = [
	"portal.website.service_worker.ServiceWorkerRenderer",
	"portal.website.gone.GoneRenderer",
	"portal.website.crawlers.CrawlerFileRenderer",
	"portal.website.blog.BlogListRenderer",
	"portal.website.missing.MissingRenderer",
]

# A customer reads only their own Service Visits, and through them its private photos
has_permission = {"Service Visit": "portal.permissions.has_service_visit_permission"}
permission_query_conditions = {"Service Visit": "portal.permissions.get_service_visit_conditions"}

# Fixes cancelling a subscription in Desk on ERPNext v15 (spec 006, Decision 20) and checks its Service Address (spec 008)
override_doctype_class = {
	"Subscription": "portal.overrides.subscription.EvergroSubscription",
	# One price a day for each customer and property (spec 070)
	"Item Price": "portal.overrides.item_price.EvergroItemPrice",
	# Keeps an answered quote Replied (spec 068)
	"Quotation": "portal.overrides.quotation.EvergroQuotation",
}

# A photo added to one of these fills the linked records that have none (spec 015)
doc_events = {
	doctype: {"on_update": "portal.services.photo_sync.sync_photo"}
	for doctype in ("User", "Contact", "Customer", "Lead")
}
# A new customer's notification switches are saved at once, so the screen shows what is stored (spec 041)
doc_events["Customer"]["after_insert"] = "portal.services.notifications.save_defaults_for_new_customer"
# The email of a Notification on a Notification Log goes to the right login and shows on the Customer (spec 061)
doc_events["Notification Log"] = {
	"before_insert": [
		"portal.services.message_email.set_email_recipient",
		"portal.services.message_whatsapp.set_whatsapp_fields",
	]
}
# A customer's tap on a quote message (spec 068)
doc_events["WhatsApp Message"] = {
	"before_insert": "portal.services.whatsapp.replies.before_insert",
	"after_insert": "portal.services.whatsapp.replies.after_insert",
}
doc_events["Communication"] = {
	"before_insert": [
		"portal.services.message_email.point_communication_at_customer",
		# The Desk's editor breaks a signature's layout (spec 068)
		"portal.services.staff_signature.restore_signature",
	]
}
# A customer stays a Website User and lands in the portal (spec 017, Decisions 15 and 16)
# Staff with an empty email signature get the company's (spec 068). After the routing, which settles the user type
doc_events["User"]["validate"] = [
	"portal.routing.validate_user",
	"portal.services.staff_signature.fill_signature",
]
# A newly saved card becomes the customer's one card (spec 009, Decisions 1 and 2)
doc_events["Paystack Customer Authorization"] = {
	"on_update": "portal.services.payments.keep_one_card",
	# Card saved: the R1 card check or any saved card (spec 049), and the welcome once a payment is there too (spec 061)
	"after_insert": [
		# First, so the visits exist when the welcome names the first one (spec 064)
		"portal.services.sign_up_lock.clear_on_payment",
		"portal.services.billing_events.send_card_saved",
		"portal.services.welcome_email.welcome_after_card",
	],
}

# Every plan says how often the crew comes, for the visit budget and the portal's frequency (spec 008)
# A campaign's questions and deals are checked when staff save it (spec 025)
doc_events["Campaign"] = {
	"validate": [
		"portal.services.offers.set_slug",
		"portal.services.offer_flow.validate_campaign",
		# A member offer may only hold deals that change the plan by themselves (spec 033)
		"portal.services.member_offer_plans.validate_member_deals",
	]
}
# A submitted quote gets its guest link at once (spec 035)
# Above the approval limit only a Founder may submit it (spec 035 Decision 7); a limit of 0 switches that off
doc_events["Quotation"] = {
	# Only the recommended plan counts in the total of a quote with plan options (spec 061)
	"validate": "portal.services.quote_choices.set_total_of_counted",
	"before_submit": [
		"portal.services.quote_prices.check_package_lines",
		"portal.services.quote_approval.check_approval",
	],
	"on_trash": "portal.services.quote_link.delete_share_keys",
	# The quote's own row and push, after its key exists (spec 049)
	"on_submit": [
		"portal.services.quote_link.make_share_key",
		"portal.services.billing_events.send_quote_sent",
	],
}
doc_events["Subscription Plan"] = {"validate": "portal.services.visit_budget.validate_visits_per_month"}
# The billing day first, then the first invoice's line discounts from the offer (spec 029 Decision 8)
doc_events["Sales Invoice"] = {
	"before_validate": [
		"portal.services.billing_day.apply_billing_day",
		"portal.services.first_invoice_discount.apply_discounts",
		# Premium's birthday month, combined with a first-invoice discount (spec 033 Decision 6)
		"portal.services.birthday_month.apply_birthday_discount",
		# A yearly invoice: one month of the offer and the annual discount as one amount, last (spec 043)
		"portal.services.first_invoice_discount.apply_year_discount",
		# The discount staff agreed on the plan, on top of the others (spec 070)
		"portal.services.subscription_discount.apply",
	],
	"after_insert": [
		"portal.services.first_invoice_discount.clear_discounts",
	],
	# The PDF reads "Standard yard maintenance", not the lawn's slices or internal plan names (display only)
	"before_print": "portal.services.service_names.set_print_lines",
}
# The same lines in frappe_paystack's invoice emails
paystack_invoice_lines = "portal.services.service_names.get_customer_lines"
# The drawn shapes give the lawn and paving areas, and the lawn area gives the band (spec 019)
doc_events["Address"] = {
	"validate": [
		"portal.services.lawn_shapes.assert_measure_unlocked",
		"portal.services.lawn_shapes.set_areas_from_shapes",
		"portal.services.area_pricing.set_area_band",
		"portal.services.route_zones.set_address_zone",
	]
}
# New Customers, leads and addresses get readable names by the owner's code (spec 022)
doc_events["Customer"]["autoname"] = "portal.services.naming.name_customer"
doc_events["Lead"]["autoname"] = "portal.services.naming.name_lead"
doc_events["Address"]["autoname"] = "portal.services.naming.name_address"
# A picture of the front of the property, refreshed when its location changes (spec 023)
doc_events["Address"]["on_update"] = [
	"portal.services.front_image.queue_front_image",
	# A new, unchecked drawing asks staff to verify it (spec 028)
	"portal.services.drawing_check.ask_to_check",
	# A sign-up's price is checked against the verified drawing (spec 029)
	"portal.services.verified_price.check_verified_price",
	# A move to a zone with another weekday moves the untouched visits after the notice date (spec 034)
	"portal.services.zone_change.move_visits",
]

# The setup guide's steps tick and clear as the records they watch change (spec 031 Decision 3)
SETUP_GUIDE_DOCTYPES = (
	"Route Zone",
	"Company",
	"Item",
	"Item Price",
	"Product Bundle",
	"Campaign",
	"Evergro Portal Settings",
	"Customer",
	# Customer defaults (spec 046)
	"Customer Group",
	"Selling Settings",
	"Accounts Settings",
	"Terms and Conditions",
)
for doctype in SETUP_GUIDE_DOCTYPES:
	events = doc_events.setdefault(doctype, {})
	for event in ("on_update", "after_delete"):
		handlers = events.get(event, [])
		handlers = [handlers] if isinstance(handlers, str) else handlers
		events[event] = [*handlers, "portal.services.setup_guide.refresh"]

# Desk's new-Customer quick entry makes the garden a Service address (spec 046 Decision 6)
doc_events["Customer"]["on_update"].append("portal.services.customer_defaults.make_first_address_service")

# The customer's notifications: the bell's list and a push where their settings allow it (spec 044)
doc_events["Service Visit"] = {"on_update": "portal.services.notification_events.send_visit_done"}
# The welcome waits for the first payment as well as the first card (spec 061)
doc_events["Payment Entry"] = {
	# Money for a cancelled sign-up enables the Customer first, or ERPNext would refuse to book it (spec 064)
	"before_validate": "portal.services.sign_up_chase.revive_for_payment",
	"on_submit": [
		# Paying what was overdue ends a visit hold at once (spec 069)
		"portal.services.visit_hold.release_after_payment",
		# A payment on the first invoice (the month or the year) unlocks the portal (spec 064)
		"portal.services.sign_up_lock.clear_on_payment",
		"portal.services.notification_events.send_payment_received",
		"portal.services.welcome_email.welcome_after_payment",
	],
}
doc_events["Customer Referral"] = {"after_insert": "portal.services.notification_events.send_referral_added"}

# More of what the customer is told (spec 049). frappe_paystack's documents are hooked here, so that app is not changed
doc_events["Sales Invoice"]["on_submit"] = [
	"portal.services.notification_events.send_invoice_issued",
	"portal.services.billing_events.send_referral_reward",
	# A fee added by amending an unpaid invoice (spec 053)
	"portal.services.billing_events.send_late_fee_added",
]
# frappe_paystack marks a declined charge Failed with db_set, which runs on_change, not on_update
doc_events["Paystack Payment Log"] = {"on_change": "portal.services.billing_events.send_payment_failed"}
doc_events["Dunning"] = {"on_submit": "portal.services.billing_events.send_invoice_overdue"}
doc_events["Tag Link"] = {"after_insert": "portal.services.billing_events.send_service_paused"}
# Only an approver publishes a blog post, and an uploaded blog image is stored as a small webp (spec 058)
doc_events["Blog Post"] = {"validate": "portal.services.blog_approval.ensure_only_approvers_publish"}
doc_events["File"] = {"after_insert": "portal.services.blog_images.convert_to_webp"}
doc_events["Subscription"] = {
	"after_insert": "portal.services.notification_events.send_plan_started",
	"on_update": [
		"portal.services.notification_events.send_plan_changed",
		"portal.services.visit_tasks.refresh_for_subscription",
	],
}
