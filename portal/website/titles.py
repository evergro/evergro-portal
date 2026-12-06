"""Titles and descriptions for search results (spec 059).

Google shows about 60 characters of a title and 160 of a description. The builders keep inside those limits, cut only
at a word and never invent a fact: a short description is extended with sentences about the business that are true of
every page."""

import re

BUSINESS_NAME = "Evergro Landscapers"
SITE_SUFFIX = f" | {BUSINESS_NAME}"
BLOG_SUFFIX = " | Evergro Blog"
TITLE_LIMIT = 60
DESCRIPTION_MINIMUM = 120
DESCRIPTION_LIMIT = 160
# Plain sentences that are true of every page, added one at a time until a short description is long enough
DESCRIPTION_FILLERS = (
	"Evergro Landscapers cares for lawns and gardens in Heidelberg and across Gauteng.",
	"Get a free estimate online.",
	"Call us or message us on WhatsApp.",
)


def strip_tags(text: str | None) -> str:
	return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text or "")).strip()


def cut_at_word(text: str, limit: int) -> str:
	if len(text) <= limit:
		return text
	if " " not in text[: limit + 1]:
		return text[:limit]
	return text[: limit + 1].rsplit(" ", 1)[0].rstrip(" ,;:-|")


def add_full_stop(text: str) -> str:
	return text if not text or text[-1] in ".!?" else text + "."


def build_title(specific: str | None, suffix: str = SITE_SUFFIX) -> str:
	"""The specific title and the suffix when both fit in 60; else the title alone, cut at a word."""
	specific = strip_tags(specific) or BUSINESS_NAME
	for known in (SITE_SUFFIX, BLOG_SUFFIX):
		specific = specific.removesuffix(known)
	if len(specific) + len(suffix) <= TITLE_LIMIT:
		return specific + suffix
	return cut_at_word(specific, TITLE_LIMIT)


def build_description(text: str | None) -> str:
	text = strip_tags(text)
	for filler in DESCRIPTION_FILLERS:
		if len(text) >= DESCRIPTION_MINIMUM:
			break
		if len(text) + len(filler) + 2 <= DESCRIPTION_LIMIT:
			text = f"{add_full_stop(text)} {filler}".strip()
	if len(text) > DESCRIPTION_LIMIT:
		text = cut_at_word(text, DESCRIPTION_LIMIT - 1).rstrip(".") + "…"
	return text
