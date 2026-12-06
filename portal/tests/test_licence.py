"""The portal is proprietary, and every place that names a licence says so (spec 059)."""

import json
from pathlib import Path

import tomllib
from frappe.tests.utils import FrappeTestCase

from portal import hooks

ROOT = Path(__file__).resolve().parents[2]


class TestLicence(FrappeTestCase):
	def test_every_licence_field_says_proprietary(self):
		self.assertEqual(hooks.app_license, "Proprietary")
		self.assertEqual(json.loads((ROOT / "package.json").read_text())["license"], "UNLICENSED")
		pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text())
		self.assertEqual(pyproject["project"]["license"], {"file": "LICENSE"})

	def test_the_licence_text_is_ours_and_the_old_texts_are_gone(self):
		text = (ROOT / "LICENSE").read_text()
		self.assertIn("All rights reserved", text)
		self.assertIn("THIRD-PARTY.md", text)
		self.assertNotIn("GNU", text)
		self.assertFalse((ROOT / "license.txt").exists())
		self.assertTrue((ROOT / "THIRD-PARTY.md").exists())
