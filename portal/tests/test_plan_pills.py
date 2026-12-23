"""Package names, contents and the Standard price (spec 060, Phase 1)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.patches import set_standard_position_70
from portal.services import offer_catalogue, offer_pricing, property_quotation
from portal.tests.test_offer_pricing import SETTINGS, get_package, use_notes_rates
from portal.tests.test_property_quotation import set_drawing
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address

AREAS = {"Lawn": 700, "Paving": 150, "Garden beds": 80}


def get_standard_share(frequency: str) -> float:
	essential, standard, premium = (
		get_package(AREAS, code, frequency) for code in ("PKG-ESSENTIAL", "PKG-STANDARD", "PKG-PREMIUM")
	)
	return (standard["perMonth"] - essential["perMonth"]) / (premium["perMonth"] - essential["perMonth"])


class TestStandardPosition(FrappeTestCase):
	def setUp(self):
		use_notes_rates()
		frappe.db.set_single_value(SETTINGS, "standard_price_position_percent", 65)

	def test_standard_sits_between_the_two_and_nearer_premium(self):
		for frequency in ("Weekly", "Fortnightly"):
			share = get_standard_share(frequency)
			self.assertAlmostEqual(share, 0.65, places=2)
			self.assertGreater(share, 0.5)

	def test_the_setting_moves_standard(self):
		frappe.db.set_single_value(SETTINGS, "standard_price_position_percent", 50)
		self.assertAlmostEqual(get_standard_share("Weekly"), 0.5, places=2)

	def test_the_sample_property_is_priced_to_the_rand(self):
		self.assertEqual(get_package(AREAS, "PKG-ESSENTIAL")["perMonth"], 1740)
		self.assertEqual(get_package(AREAS, "PKG-PREMIUM")["perMonth"], 2456)
		self.assertEqual(get_package(AREAS, "PKG-STANDARD")["perMonth"], 2205.4)

	def test_biweekly_follows_the_uplift(self):
		frappe.db.set_single_value(SETTINGS, "fortnightly_uplift_percent", 30)
		weekly = get_package(AREAS, "PKG-ESSENTIAL")
		fortnightly = get_package(AREAS, "PKG-ESSENTIAL", "Fortnightly")
		self.assertEqual(fortnightly["visitsPerMonth"], 2)
		self.assertAlmostEqual(fortnightly["perVisit"], weekly["perVisit"] * 1.3)

	def test_settings_refuse_a_position_outside_one_to_ninety_nine(self):
		for value in (0, 100, 150):
			settings = frappe.get_doc(SETTINGS)
			settings.standard_price_position_percent = value
			with self.assertRaises(frappe.ValidationError):
				settings.validate()

	def test_standard_has_its_own_price_without_garden_beds(self):
		"""Also on a lawn over 1,200 m², which has no GreenCare size, so Premium is quoted by hand."""
		for lawn, is_premium_by_hand in ((700, False), (1500, True)):
			with self.subTest(lawn=lawn):
				areas = {"Lawn": lawn, "Paving": 150, "Garden beds": 0}
				essential, standard, premium = (
					get_package(areas, code) for code in ("PKG-ESSENTIAL", "PKG-STANDARD", "PKG-PREMIUM")
				)
				self.assertEqual(premium["isQuote"], is_premium_by_hand)
				# The biggest GreenCare size, R540, is what Premium adds on both lawns
				self.assertAlmostEqual(standard["perMonth"], essential["perMonth"] + 540 * 0.65, delta=0.02)

	def test_the_patch_moves_the_old_default_and_keeps_a_chosen_one(self):
		for before, after in ((65, 70), (80, 80), (70, 70)):
			frappe.db.set_single_value(SETTINGS, "standard_price_position_percent", before)
			set_standard_position_70.execute()
			self.assertEqual(frappe.db.get_single_value(SETTINGS, "standard_price_position_percent"), after)


class TestNamesAndContents(FrappeTestCase):
	def setUp(self):
		use_notes_rates()

	def test_each_package_is_named_with_its_frequency(self):
		self.assertEqual(get_package(AREAS, "PKG-STANDARD")["name"], "Standard Yard Maintenance - Weekly")
		self.assertEqual(
			get_package(AREAS, "PKG-PREMIUM", "Fortnightly")["name"],
			"Premium Yard Maintenance - Biweekly",
		)
		self.assertEqual(get_package(AREAS, "PKG-ESSENTIAL")["label"], "Essential")

	def test_the_plan_name_is_the_package_name(self):
		self.assertEqual(
			offer_pricing.get_package_plan_name("PKG-STANDARD", "Fortnightly", "Year"),
			"Standard Yard Maintenance - Biweekly, paid yearly",
		)

	def test_standard_adds_bed_work_and_hard_surface_weed_control_to_essential(self):
		essential = get_package(AREAS, "PKG-ESSENTIAL")["includes"]
		standard = get_package(AREAS, "PKG-STANDARD")["includes"]
		self.assertEqual(
			[line for line in standard if line not in essential],
			["Flower bed maintenance: turning and weeding", "Hard surface weed control"],
		)

	def test_premium_adds_fertilization_and_lawn_weed_control_and_nothing_about_aeration(self):
		standard = get_package(AREAS, "PKG-STANDARD")["includes"]
		premium = get_package(AREAS, "PKG-PREMIUM")["includes"]
		added = [line for line in premium if line not in standard]
		self.assertEqual(added[0], "GreenCare: fertilization and lawn weed control")
		self.assertTrue(all(line in premium for line in standard))
		self.assertFalse(any("aeration" in line.lower() or "fertiliser" in line.lower() for line in premium))

	def test_the_retired_add_ons_are_not_offered(self):
		offered = {add_on["id"] for add_on in offer_pricing.get_add_ons(AREAS)}
		self.assertFalse(offered & set(offer_catalogue.RETIRED_ADD_ONS))

	def test_an_add_on_explains_what_we_do_in_plain_words(self):
		add_on = next(row for row in offer_pricing.get_add_ons(AREAS) if row["id"] == "SRV-POOP-SCOOP-ADDON")
		self.assertNotIn("<", add_on["description"])
		self.assertLessEqual(add_on["description"].count(". "), 1)


class TestLinesAddUp(FrappeTestCase):
	"""A quote's lines are what the subscription bills, so they add up to the package price for either frequency."""

	def setUp(self):
		use_notes_rates()
		frappe.db.set_single_value(SETTINGS, "fortnightly_uplift_percent", 30)
		customer = make_customer_with_login("plan-pills-lines@example.com", "Plan Pills Lines")
		address = frappe.db.get_value("Address", {"address_title": customer, "address_line1": "1 Pill Road"})
		self.address = frappe.get_doc("Address", address or make_address(customer, "1 Pill Road", "Other"))
		set_drawing(self.address.name, 700, 150, 80)
		self.address.reload()

	def test_every_package_adds_up_weekly_and_biweekly(self):
		for frequency in ("Weekly", "Fortnightly"):
			for package in ("PKG-ESSENTIAL", "PKG-STANDARD", "PKG-PREMIUM"):
				lines = property_quotation.get_drawing_lines(self.address, package, frequency, [])
				total = sum(line["qty"] * line["rate"] for line in lines)
				expected = get_package(AREAS, package, frequency)["perMonth"]
				self.assertAlmostEqual(total, expected, delta=0.05, msg=f"{package} {frequency}")

	def test_the_package_is_one_line_that_says_how_often(self):
		[line] = property_quotation.get_drawing_lines(self.address, "PKG-STANDARD", "Weekly", [])
		self.assertEqual(line["item_code"], "PKG-YARD-STANDARD-WEEKLY")
		self.assertEqual(line["description"], "Standard Yard Maintenance - Weekly, 4 visits a month")


class TestQuoteLines(FrappeTestCase):
	def setUp(self):
		use_notes_rates()

	def serialize(self, item_code: str, qty: float, description: str = ""):
		from portal.services import quote_link

		item_name = frappe.db.get_value("Item", item_code, "item_name")
		row = frappe._dict(
			name="row-1",
			item_code=item_code,
			item_name=item_name,
			description=description,
			qty=qty,
			amount=100,
		)
		return quote_link.serialize_line(row, qty)

	def test_a_package_line_reads_as_the_plan_with_its_frequency(self):
		weekly = self.serialize("PKG-STANDARD", 4)
		biweekly = self.serialize("PKG-PREMIUM", 2)
		self.assertEqual(weekly["name"], "Standard Yard Maintenance - Weekly")
		self.assertEqual(weekly["description"], "4 visits a month")
		self.assertEqual(biweekly["name"], "Premium Yard Maintenance - Biweekly")

	def test_an_add_on_line_says_what_we_do(self):
		line = self.serialize("SRV-POOP-SCOOP-ADDON", 1, "Weekly Dog Poop Scoop - Monthly Add-On, a month")
		self.assertEqual(line["name"], "Weekly Dog Poop Scoop")
		self.assertIn("scoop", line["description"].lower())
		self.assertNotIn("<", line["description"])
