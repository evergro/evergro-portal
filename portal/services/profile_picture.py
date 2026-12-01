import io
from typing import BinaryIO

import frappe
from frappe import _
from PIL import Image, ImageOps, UnidentifiedImageError

from portal.services.photo_sync import spread_photo
from portal.services.profile import get_image_url

# The image's real content decides, not its name. HEIC is left out because browsers cannot show it.
ALLOWED_FORMATS = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}
# Sharp enough for the largest avatar on a phone's screen, and small enough to load at once
LARGEST_SIDE = 512


class InvalidPicture(frappe.ValidationError):
	pass


def save_profile_picture(stream: BinaryIO) -> str:
	"""Store the picture privately on the logged in User and return the URL the screen shows it from."""
	user = frappe.session.user
	content, extension = get_clean_picture(read_upload(stream))
	picture = frappe.get_doc(
		{
			"doctype": "File",
			"file_name": f"profile-picture.{extension}",
			"content": content,
			"is_private": 1,
			"attached_to_doctype": "User",
			"attached_to_name": user,
			"attached_to_field": "user_image",
		}
	).insert(ignore_permissions=True)
	delete_old_picture(user, keep=picture.name)
	frappe.db.set_value("User", user, "user_image", picture.file_url)
	spread_photo("User", user, picture.file_url)
	return get_image_url(picture.file_url)


def get_max_bytes() -> int:
	return frappe.get_single("Evergro Portal Settings").max_profile_picture_mb * 1024 * 1024


def read_upload(stream: BinaryIO) -> bytes:
	limit = get_max_bytes()
	# One byte past the limit is enough to know it is too big, without reading a huge upload into memory
	content = stream.read(limit + 1)
	if not content:
		frappe.throw(_("Choose a picture."), InvalidPicture)
	if len(content) > limit:
		frappe.throw(
			_("That picture is too big. The largest is {0} MB.").format(limit // (1024 * 1024)),
			InvalidPicture,
		)
	return content


def get_clean_picture(content: bytes) -> tuple[bytes, str]:
	"""The picture turned upright, made smaller and saved again, which drops the camera's metadata such as where it was taken."""
	try:
		# Frappe sets ImageFile.LOAD_TRUNCATED_IMAGES for the whole process, so load() alone accepts a broken file.
		# verify() checks the file's own integrity; it leaves the image unusable, so it is opened again.
		Image.open(io.BytesIO(content)).verify()
		image = Image.open(io.BytesIO(content))
		image_format = image.format
		image.load()
	except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError):
		image_format = None
	if image_format not in ALLOWED_FORMATS:
		frappe.throw(_("Choose a JPEG, PNG or WebP picture."), InvalidPicture)
	image = ImageOps.exif_transpose(image)
	image.thumbnail((LARGEST_SIDE, LARGEST_SIDE))
	if image_format == "JPEG" and image.mode not in ("RGB", "L"):
		image = image.convert("RGB")
	output = io.BytesIO()
	image.save(output, format=image_format)
	return output.getvalue(), ALLOWED_FORMATS[image_format]


def delete_old_picture(user: str, keep: str) -> None:
	old_url = frappe.db.get_value("User", user, "user_image")
	if not old_url:
		return
	# Only a file attached to this user; a shared or public file stays
	old_files = frappe.get_all(
		"File",
		{"file_url": old_url, "attached_to_doctype": "User", "attached_to_name": user, "name": ("!=", keep)},
		pluck="name",
	)
	for name in old_files:
		frappe.delete_doc("File", name, ignore_permissions=True)
