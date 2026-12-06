"""Write THIRD-PARTY.md from the dependencies in package.json, frontend/package.json and pyproject.toml (spec 059).

Run it from the repo root after a dependency changes: `python3 scripts/generate_third_party.py`. Licences come from the
installed packages (`frontend/node_modules`, and `importlib.metadata` for Python), so install first."""

import json
import re
from importlib import metadata
from pathlib import Path

import tomllib

ROOT = Path(__file__).resolve().parent.parent
APPS = (
	("Frappe Framework", "MIT", "The framework the portal is an app of"),
	("ERPNext", "GPL-3.0", "The portal imports ERPNext Python code (sales, subscriptions, payments)"),
	("Frappe CRM", "AGPL-3.0", "Read and written as data (leads and notes); no code is imported"),
	("Raven", "AGPL-3.0", "Called through its API for the staff chat; no code is imported"),
	("Print Designer", "AGPL-3.0", "Runs beside the portal for print formats; no code is imported"),
	("Wiki", "MIT", "Runs beside the portal; no code is imported"),
	("Frappe Payments", "MIT", "Runs beside the portal; no code is imported"),
)


def get_node_rows(package_file: Path) -> list[tuple[str, str, str]]:
	data = json.loads(package_file.read_text())
	rows = []
	for group in ("dependencies", "devDependencies"):
		for name, _wanted in sorted(data.get(group, {}).items()):
			installed = package_file.parent / "node_modules" / name / "package.json"
			info = json.loads(installed.read_text()) if installed.exists() else {}
			rows.append(
				(
					name,
					info.get("license", "not installed"),
					"runtime" if group == "dependencies" else "build and test",
				)
			)
	return rows


def get_python_rows() -> list[tuple[str, str, str]]:
	dependencies = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["dependencies"]
	rows = []
	for line in dependencies:
		name = re.split(r"[~=<>! ]", line)[0]
		try:
			info = metadata.metadata(name)
			licence = info.get("License-Expression") or info.get("License") or "unknown"
		except metadata.PackageNotFoundError:
			licence = "not installed"
		rows.append((name, licence, "runtime"))
	return rows


def to_table(rows: list[tuple[str, str, str]], last_column: str = "Used for") -> str:
	lines = [f"| Package | Licence | {last_column} |", "| :--- | :--- | :--- |"]
	return "\n".join(lines + [f"| {name} | {licence} | {use} |" for name, licence, use in rows])


def main() -> None:
	apps = to_table([(name, licence, use) for name, licence, use in APPS])
	text = f"""# Third-party components

The Evergro Portal is proprietary (see `LICENSE`). The components below keep their own licences. This is not legal advice. This file is written by `scripts/generate_third_party.py`; do not edit it by hand.

## Frappe apps the portal runs on

{apps}

The licences of these apps are those in each app's repository. Check them again when an app is upgraded.

## Python packages

{to_table(get_python_rows(), "Kind")}

## Frontend packages (frontend/package.json)

{to_table(get_node_rows(ROOT / "frontend" / "package.json"), "Kind")}
"""
	(ROOT / "THIRD-PARTY.md").write_text(text)


if __name__ == "__main__":
	main()
