"""Serves the portal's service worker at `/portal-sw.js` (spec 036).

A service worker only controls pages under its own folder. Built assets live under `/assets/portal/portal/`, so the
worker that must control `/portal` is served from the site root, from the built file."""

import os

import frappe
from frappe.website.page_renderers.base_renderer import BaseRenderer
from werkzeug.wrappers import Response

PATH = "portal-sw.js"


def get_built_file() -> str:
	return frappe.get_app_path("portal", "public", "portal", PATH)


class ServiceWorkerRenderer(BaseRenderer):
	def can_render(self):
		return self.path == PATH and os.path.exists(get_built_file())

	def render(self):
		with open(get_built_file(), "rb") as worker:
			response = Response(worker.read(), status=200, content_type="text/javascript; charset=utf-8")
		# Browsers check for a new worker on each visit; no-cache makes that check reach the server
		response.headers["Cache-Control"] = "no-cache"
		return response
