"""Takes the header, team card and footer out of an email that brings its own, so the shell draws the same ones around every
email (spec 068). Production's older templates, frappe_paystack's emails and staff signatures all bring some."""

import re

from bs4 import BeautifulSoup

SLOGAN = "professionallandscapingandlawncare"
# What the rows of a header may say; a row that says more is part of the message
HEADER_WORDS = ("", "evergro", "evergrolandscapers", SLOGAN, f"evergro{SLOGAN}")
LOGO = re.compile(r"Logo(%20| )(Landscape|Icon)(%20| )White\.png")
FOOTER = re.compile("@evergrolandscapers")
TEAM = re.compile("The Evergro Landscapers team", re.IGNORECASE)
DARK_GREEN = "#073b24"
OUTER_SPACE = re.compile(r"(padding(?:-top|-bottom)?|border-radius):[^;]+")


def take_out(content: str) -> dict:
	"""The message without them, and whether it was a full design, whose rows bring their own space at the sides."""
	soup = BeautifulSoup(content, "html.parser")
	has_header = take_out_header(soup)
	has_footer = take_out_footer(soup)
	has_card = take_out_team_card(soup)
	if not (has_header or has_footer or has_card):
		return {"content": content, "is_full_width": False}
	return {"content": str(soup), "is_full_width": has_header}


def is_new(element) -> bool:
	"""Not in the quoted history of a reply."""
	return element.find_parent("blockquote") is None


def get_letters(element) -> str:
	return "".join(element.get_text().split()).lower()


def take_out_header(soup) -> bool:
	marks = [*soup.find_all("img", src=LOGO), *soup.find_all("p", string=re.compile(r"^\s*evergro\s*$"))]
	rows = [row for mark in marks if is_new(mark) and (row := get_header_row(mark))]
	if not rows:
		return False
	take_out_band(rows[0])
	return True


def get_header_row(mark):
	"""The widest row around the logo that holds nothing of the message."""
	return next(
		(row for row in reversed(mark.find_parents("tr")) if get_letters(row) in HEADER_WORDS),
		None,
	)


def take_out_footer(soup) -> bool:
	for text in soup.find_all(string=FOOTER):
		cell = text.find_parent("td", style=lambda style: style and DARK_GREEN in style.lower())
		if cell and is_new(cell):
			take_out_band(cell.find_parent("tr"))
			return True
	return False


def take_out_team_card(soup) -> bool:
	"""The team's card only: a person's card says who wrote the email."""
	for text in soup.find_all(string=TEAM):
		card = text.find_parent(style=lambda style: style and "border-left" in style.lower())
		if card and is_new(card):
			card.decompose()
			return True
	return False


def take_out_band(row) -> None:
	"""The row and the coloured lines under it. The space the design kept around itself goes too, or it would show as a
	gap between the shell and the message."""
	for around in row.find_parents(["td", "table"]):
		if around.get("style"):
			around["style"] = OUTER_SPACE.sub(r"\1: 0", around["style"])
	table = row.find_parent("table")
	for sibling in row.find_next_siblings("tr"):
		if get_letters(sibling) not in HEADER_WORDS or sibling.find("img"):
			break
		sibling.decompose()
	row.decompose()
	if table and not get_letters(table) and not table.find("img"):
		table.decompose()
