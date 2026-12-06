"""Every picture in a blog post gets its size and lazy loading, so the text does not jump when pictures arrive and a
long post does not load all of them at once (spec 058). Staff write posts with the editor, which adds neither."""

import re

import frappe
from frappe.utils import escape_html
from PIL import Image

IMAGE_TAG = re.compile(r"<img\b[^>]*>", re.IGNORECASE)
SOURCE = re.compile(r'\bsrc="(/files/[^"?#]+)"')


def get_size(source: str) -> tuple[int, int] | None:
	path = frappe.get_site_path("public", *source.lstrip("/").split("/"))
	try:
		with Image.open(path) as image:
			return image.size
	except (OSError, ValueError):
		return None


def complete_tag(tag: str, fallback_alt: str | None = None) -> str:
	additions = []
	if fallback_alt and not re.search(r"\balt=", tag):
		# A picture with no description is read as an empty one; the post's title is the honest minimum
		additions.append(f'alt="{escape_html(fallback_alt)}"')
	if "loading=" not in tag:
		additions.append('loading="lazy"')
	if "decoding=" not in tag:
		additions.append('decoding="async"')
	source = SOURCE.search(tag)
	size = get_size(source.group(1)) if source and "width=" not in tag else None
	if size:
		additions.append(f'width="{size[0]}" height="{size[1]}"')
	if not additions:
		return tag
	return tag.rstrip(">").rstrip("/").rstrip() + " " + " ".join(additions) + ">"


def add_image_attributes(html: str | None, fallback_alt: str | None = None) -> str | None:
	return IMAGE_TAG.sub(lambda match: complete_tag(match.group(0), fallback_alt), html) if html else html
