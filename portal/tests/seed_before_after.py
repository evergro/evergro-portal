"""Demo before and after photos for the dev site (spec 055). Never a patch: production must not get drawn photos.

bench --site evergro.local execute portal.tests.seed_before_after.seed_demo_photos
"""

import io
import random

import frappe
from frappe.utils.file_manager import save_file
from PIL import Image, ImageDraw, ImageFilter

SIZE = (960, 640)
HORIZON = 230
# item code -> (item name when it has to be made, scene)
DEMO_ITEMS = {
	"SVC-CLEANUP": ("Once-off clean-up", "cleanup"),
	"SRV-MULCH": ("Mulch", "mulch"),
	"SVC-GREENCARE-SM": ("GreenCare: fertilization and lawn weed control", "greencare"),
	"SRV-PAVE-WEED-ADDON": ("Pavement Weed Control - Monthly Add-On", "weeds"),
}
CAPTIONS = {
	"cleanup": "Overgrown and littered, then cleared in one visit.",
	"mulch": "Bare soil, then a fresh mulch bed.",
	"greencare": "Thin, yellow lawn, then fed and kept free of weeds.",
	"weeds": "Weeds in every paving joint, then clean.",
}


def draw_scene(scene: str, is_after: bool) -> bytes:
	"""A simple photo-like garden: sky, hedge, ground, then what the scene adds or removes."""
	rng = random.Random(f"{scene}-{is_after}")
	image = Image.new("RGB", SIZE, (176, 214, 240))
	draw = ImageDraw.Draw(image)
	for x in range(0, SIZE[0], 40):
		draw.ellipse((x - 30, HORIZON - 70 - rng.randint(0, 30), x + 60, HORIZON + 20), fill=(52, 104, 58))
	ground = {
		"cleanup": (96, 130, 62),
		"mulch": (150, 112, 78),
		"greencare": (150, 150, 70),
		"weeds": (170, 165, 158),
	}[scene]
	if is_after:
		ground = {
			"cleanup": (74, 150, 70),
			"mulch": (74, 150, 70),
			"greencare": (58, 158, 66),
			"weeds": (186, 182, 176),
		}[scene]
	draw.rectangle((0, HORIZON, SIZE[0], SIZE[1]), fill=ground)
	DRAWERS[scene](draw, rng, is_after)
	image = image.filter(ImageFilter.GaussianBlur(1.1))
	buffer = io.BytesIO()
	image.save(buffer, "JPEG", quality=82)
	return buffer.getvalue()


def scatter(draw, rng, count, colours, radius, top=HORIZON + 10):
	for _ in range(count):
		x, y, r = rng.randint(0, SIZE[0]), rng.randint(top, SIZE[1]), rng.randint(*radius)
		draw.ellipse((x - r, y - r, x + r, y + r), fill=rng.choice(colours))


def draw_cleanup(draw, rng, is_after):
	if is_after:
		for y in range(HORIZON, SIZE[1], 36):
			draw.rectangle((0, y, SIZE[0], y + 18), fill=(66, 140, 64))
		return
	scatter(draw, rng, 70, [(60, 90, 40), (120, 96, 60), (80, 70, 50)], (10, 34))
	scatter(draw, rng, 18, [(210, 210, 205), (60, 100, 160), (190, 60, 50)], (6, 12))


def draw_mulch(draw, rng, is_after):
	draw.rectangle((120, 330, 840, 600), fill=(86, 56, 36) if is_after else (126, 96, 68))
	scatter(
		draw,
		rng,
		900 if is_after else 120,
		[(70, 44, 28), (100, 66, 42), (58, 38, 26)] if is_after else [(110, 84, 58), (140, 108, 78)],
		(2, 5),
		top=330,
	)
	for x in (240, 480, 720):
		draw.ellipse((x - 40, 380, x + 40, 450), fill=(46, 122, 60))


def draw_greencare(draw, rng, is_after):
	colours = (
		[(40, 140, 60), (70, 170, 70), (50, 120, 50)]
		if is_after
		else [(160, 150, 70), (120, 120, 60), (176, 140, 80)]
	)
	scatter(draw, rng, 1400 if is_after else 500, colours, (3, 7))


def draw_weeds(draw, rng, is_after):
	for x in range(0, SIZE[0], 120):
		draw.line((x, HORIZON, x - 160, SIZE[1]), fill=(120, 116, 110), width=3)
	for y in range(HORIZON + 40, SIZE[1], 70):
		draw.line((0, y, SIZE[0], y), fill=(120, 116, 110), width=3)
	if not is_after:
		scatter(draw, rng, 140, [(60, 130, 50), (90, 150, 60), (40, 100, 40)], (4, 11))


DRAWERS = {"cleanup": draw_cleanup, "mulch": draw_mulch, "greencare": draw_greencare, "weeds": draw_weeds}


def attach_photo(item_code: str, fieldname: str, scene: str, is_after: bool) -> str:
	"""A public file, so a guest with the quote link can open it."""
	suffix = "after" if is_after else "before"
	file = save_file(
		f"demo-{scene}-{suffix}.jpg", draw_scene(scene, is_after), "Item", item_code, is_private=0
	)
	frappe.db.set_value("Item", item_code, fieldname, file.file_url)
	return file.file_url


def ensure_item(item_code: str, item_name: str) -> bool:
	if frappe.db.exists("Item", item_code):
		return True
	frappe.get_doc(
		{
			"doctype": "Item",
			"item_code": item_code,
			"item_name": item_name,
			"item_group": frappe.db.get_value("Item Group", {"is_group": 0}),
			"stock_uom": "Nos",
			"is_stock_item": 0,
		}
	).insert(ignore_permissions=True)
	return True


def set_pair(item_code: str, scene: str) -> None:
	# A rerun replaces the drawn files instead of piling up copies
	for name in frappe.get_all(
		"File",
		{"attached_to_doctype": "Item", "attached_to_name": item_code, "file_name": ["like", "demo-%"]},
		pluck="name",
	):
		frappe.delete_doc("File", name, ignore_permissions=True, force=True)
	frappe.db.set_value("Item", item_code, "custom_before_after_caption", CAPTIONS[scene])
	attach_photo(item_code, "custom_before_image", scene, False)
	attach_photo(item_code, "custom_after_image", scene, True)


def seed_demo_photos() -> str:
	"""Give the demo items a drawn pair. Refuses to run on a site that is not a *.local dev site."""
	if not frappe.local.site.endswith(".local"):
		frappe.throw("Demo photos are for *.local sites only")
	done = []
	for item_code, (item_name, scene) in DEMO_ITEMS.items():
		if frappe.db.exists("Item", item_code) or item_code == "SRV-MULCH":
			ensure_item(item_code, item_name)
			set_pair(item_code, scene)
			done.append(item_code)
	frappe.db.commit()
	return ", ".join(done)


def seed_before_after_quote() -> str:
	"""A fresh open quote whose included line and first extra have a drawn pair and whose last extra has none.
	Returns "name|guest link"."""
	from portal.tests.e2e_seed import seed_quote_page

	if not get_pair_codes():
		seed_demo_photos()
	name, link = seed_quote_page().split("|")
	rows = frappe.get_all("Quotation Item", {"parent": name}, pluck="name", order_by="idx")
	for row, item_code in zip(rows, ("SVC-CLEANUP", "SRV-MULCH"), strict=False):
		frappe.db.set_value("Quotation Item", row, "item_code", item_code)
	frappe.db.commit()
	return f"{name}|{link}"


def get_pair_codes() -> list[str]:
	return frappe.get_all(
		"Item", {"item_code": ["in", list(DEMO_ITEMS)], "custom_before_image": ["is", "set"]}, pluck="name"
	)
