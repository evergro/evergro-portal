"""Run with: python3 -m unittest scripts/test_generate_tree.py"""

import importlib.util
import shutil
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "generate_tree.py"
spec = importlib.util.spec_from_file_location("generate_tree", SCRIPT)
generate_tree = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generate_tree)


class TestTreeLeavesOutIgnoredFiles(unittest.TestCase):
	def test_a_file_git_ignores_is_not_in_the_tree(self):
		folder = generate_tree.ROOT / "frontend" / "test-results"
		existed = folder.exists()
		folder.mkdir(exist_ok=True)
		(folder / "runtime-file.lock").write_text("")
		try:
			self.assertNotIn("runtime-file.lock", generate_tree.get_tree())
		finally:
			if existed:
				(folder / "runtime-file.lock").unlink()
			else:
				shutil.rmtree(folder)

	def test_a_tracked_file_is_in_the_tree(self):
		self.assertIn("generate_tree.py", generate_tree.get_tree())


if __name__ == "__main__":
	unittest.main()
