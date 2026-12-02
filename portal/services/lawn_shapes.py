"""The grass and paving shapes drawn on a property's map, and the areas worked out from them (spec 019, phase 4).

The shapes live on the Address as JSON. The two totals are worked out here from the shapes, never taken from the
browser, so a save from the portal and a save from Desk give the same numbers.
"""

import json
import math

import frappe
from frappe import _
from frappe.utils import flt

SETTINGS = "Evergro Portal Settings"
TYPES = ("grass", "paving", "beds")
MINIMUM_POINTS = 3
MAXIMUM_POINTS = 200
MAXIMUM_SHAPES = 50
# Google's WGS84 radius, so an area here equals google.maps.geometry.spherical.computeArea in the browser
EARTH_RADIUS = 6378137


class InvalidShapes(frappe.ValidationError):
	pass


def get_path_area(path: list[dict]) -> float:
	"""The area of a closed path on the sphere in m², by the spherical excess of polar triangles, as Google does it."""
	if len(path) < MINIMUM_POINTS:
		return 0.0
	total = 0.0
	previous = path[-1]
	for point in path:
		total += get_polar_triangle_area(point, previous)
		previous = point
	return abs(total * EARTH_RADIUS * EARTH_RADIUS)


def get_polar_triangle_area(point: dict, previous: dict) -> float:
	tangent = math.tan((math.pi / 2 - math.radians(point["lat"])) / 2)
	previous_tangent = math.tan((math.pi / 2 - math.radians(previous["lat"])) / 2)
	delta_longitude = math.radians(point["lng"]) - math.radians(previous["lng"])
	product = tangent * previous_tangent
	return 2 * math.atan2(product * math.sin(delta_longitude), 1 + product * math.cos(delta_longitude))


def get_totals(shapes: list[dict]) -> dict:
	totals = {kind: 0.0 for kind in TYPES}
	for shape in shapes:
		totals[shape["type"]] += get_path_area(shape["path"])
	return {kind: round(area, 1) for kind, area in totals.items()}


def get_valid_shapes(value) -> list[dict]:
	"""The shapes as a clean list, or a plain refusal. Each has a type and 3 to 200 points on the map."""
	try:
		shapes = json.loads(value) if isinstance(value, str) else value
	except ValueError:
		shapes = None
	if not isinstance(shapes, list) or not 1 <= len(shapes) <= MAXIMUM_SHAPES:
		frappe.throw(_("Draw at least one shape on the map."), InvalidShapes)
	return [get_valid_shape(shape) for shape in shapes]


def get_valid_shape(shape) -> dict:
	try:
		kind, points = shape["type"], shape["path"]
		path = [{"lat": flt(point["lat"]), "lng": flt(point["lng"])} for point in points]
	except (KeyError, TypeError):
		frappe.throw(_("That shape is not valid."), InvalidShapes)
	if kind not in TYPES or not MINIMUM_POINTS <= len(path) <= MAXIMUM_POINTS:
		frappe.throw(_("Each shape needs at least 3 points."), InvalidShapes)
	if any(not -90 <= point["lat"] <= 90 or not -180 <= point["lng"] <= 180 for point in path):
		frappe.throw(_("That shape is not on the map."), InvalidShapes)
	return {"type": kind, "path": path}


def assert_within_limit(totals: dict) -> None:
	largest = frappe.db.get_single_value(SETTINGS, "max_lawn_area")
	if any(area > largest for area in totals.values()):
		frappe.throw(
			_("Draw less than {0} square metres of grass and of paving.").format(largest), InvalidShapes
		)


MEASURE_FIELDS = ("custom_lawn_area", "custom_paving_area", "custom_beds_area")


def assert_measure_unlocked(address, method=None) -> None:
	"""Address validate hook, first in line: while the saved address is Verified by staff, the shapes and areas cannot
	change for anyone. Staff untick the box and save, change the measure, then tick it again (spec 025)."""
	before = address.get_doc_before_save()
	if not before or not before.get("custom_lawn_verified"):
		return
	if get_shapes_text(before) != get_shapes_text(address) or any(
		flt(before.get(field)) != flt(address.get(field)) for field in MEASURE_FIELDS
	):
		frappe.throw(
			_(
				"The measurement is verified. Untick Verified by staff and save before you change the lawn, paving or beds."
			),
			frappe.PermissionError,
		)


def get_shapes_text(address) -> str:
	try:
		return json.dumps(get_valid_shapes(address.get("custom_lawn_shapes") or "[]"), sort_keys=True)
	except InvalidShapes:
		return str(address.get("custom_lawn_shapes"))


def set_areas_from_shapes(address, method=None) -> None:
	"""Address validate hook: with shapes drawn, the lawn and paving areas follow them. Without, staff may type the areas."""
	if not address.get("custom_lawn_shapes"):
		return
	shapes = get_valid_shapes(address.custom_lawn_shapes)
	totals = get_totals(shapes)
	assert_within_limit(totals)
	address.custom_lawn_shapes = json.dumps(shapes)
	address.custom_lawn_area = totals["grass"]
	address.custom_paving_area = totals["paving"]
	address.custom_beds_area = totals["beds"]
