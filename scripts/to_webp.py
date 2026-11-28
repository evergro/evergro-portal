"""Convert the PNG screenshots in a folder to WebP for the docs.

Run: uv run --no-project --with pillow python scripts/to_webp.py <png folder> docs/images/guides
"""

import sys
from pathlib import Path

from PIL import Image


def main(source: Path, destination: Path) -> None:
	destination.mkdir(parents=True, exist_ok=True)
	for png in sorted(source.glob("*.png")):
		target = destination / f"{png.stem}.webp"
		Image.open(png).save(target, "WEBP", quality=88, method=6)
		print(f"{target} {target.stat().st_size // 1024} KB")


if __name__ == "__main__":
	if len(sys.argv) != 3:
		sys.exit(__doc__)
	main(Path(sys.argv[1]), Path(sys.argv[2]))
