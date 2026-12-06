"""A blog image is stored as a small webp (spec 058).

With about ten posts a week, full-size camera photos would make the blog slow. After a public image is uploaded for a
blog post it is shrunk to a fixed width and saved as webp, and the File record points at the new file, so the upload
answer and the post's text already carry the final address."""

import os

import frappe
from frappe.utils.file_manager import get_content_hash
from PIL import Image, ImageOps

BLOG_DOCTYPES = ("Blog Post", "Blog Category", "Blogger")
BLOG_FOLDER = "Home/Blog"
CONVERTIBLE_EXTENSIONS = (".jpg", ".jpeg", ".png")
MAX_WIDTH = 1600
QUALITY = 80


def convert_to_webp(file, method=None) -> None:
	extension = os.path.splitext(file.file_name or "")[1].lower()
	if (
		file.is_private
		or file.is_folder
		or extension not in CONVERTIBLE_EXTENSIONS
		or not is_blog_image(file)
	):
		return
	old_path = file.get_full_path()
	new_name = get_free_name(os.path.splitext(file.file_name)[0] + ".webp")
	new_path = frappe.get_site_path("public", "files", new_name)
	with Image.open(old_path) as image:
		image = ImageOps.exif_transpose(image)
		image.thumbnail((MAX_WIDTH, MAX_WIDTH))
		image.save(new_path, "WEBP", quality=QUALITY, method=6)
	with open(new_path, "rb") as converted:
		content_hash = get_content_hash(converted.read())
	values = {
		"file_name": new_name,
		"file_url": f"/files/{new_name}",
		"file_size": os.path.getsize(new_path),
		"content_hash": content_hash,
	}
	file.db_set(values)
	file.update(values)
	os.remove(old_path)


def is_blog_image(file) -> bool:
	return file.attached_to_doctype in BLOG_DOCTYPES or file.folder == BLOG_FOLDER


def get_free_name(name: str) -> str:
	if not os.path.exists(frappe.get_site_path("public", "files", name)):
		return name
	stem, extension = os.path.splitext(name)
	return f"{stem}-{frappe.generate_hash(length=6)}{extension}"
