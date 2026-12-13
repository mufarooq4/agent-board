import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from textkit import normalize_whitespace, slugify, word_count  # noqa: E402
from textkit.cli import main  # noqa: E402


class TestCore(unittest.TestCase):
    def test_normalize_whitespace(self):
        self.assertEqual(normalize_whitespace("  a \n\t b  "), "a b")

    def test_slugify(self):
        self.assertEqual(slugify("Hello, World!"), "hello-world")
        self.assertEqual(slugify("Café au lait"), "cafe-au-lait")
        self.assertEqual(slugify(""), "")

    def test_word_count(self):
        self.assertEqual(word_count(""), 0)
        self.assertEqual(word_count("one two  three"), 3)
        self.assertEqual(word_count("don't stop well-known"), 3)

    def test_cli_words(self):
        self.assertEqual(main(["words", "a b c"]), 0)


if __name__ == "__main__":
    unittest.main()
