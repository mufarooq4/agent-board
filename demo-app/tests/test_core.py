import sys
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from textkit import normalize_whitespace, reading_stats, slugify, word_count  # noqa: E402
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

    def test_reading_stats_empty(self):
        self.assertEqual(
            reading_stats(""),
            {"words": 0, "characters": 0, "sentences": 0, "reading_minutes": 0},
        )
        self.assertEqual(
            reading_stats("   \n\t "),
            {"words": 0, "characters": 0, "sentences": 0, "reading_minutes": 0},
        )

    def test_reading_stats_no_ending_punctuation(self):
        self.assertEqual(
            reading_stats("one two three"),
            {"words": 3, "characters": 11, "sentences": 1, "reading_minutes": 1},
        )

    def test_reading_stats_multiple_sentences(self):
        self.assertEqual(
            reading_stats("Hi there. Bye! What?"),
            {"words": 4, "characters": 17, "sentences": 3, "reading_minutes": 1},
        )

    def test_reading_stats_ignores_whitespace(self):
        self.assertEqual(
            reading_stats("  a   b\n\nc  "),
            {"words": 3, "characters": 3, "sentences": 1, "reading_minutes": 1},
        )

    def test_reading_stats_reading_speed_boundary(self):
        two_hundred = " ".join(["word"] * 200)
        two_hundred_one = " ".join(["word"] * 201)
        self.assertEqual(reading_stats(two_hundred)["reading_minutes"], 1)
        self.assertEqual(reading_stats(two_hundred_one)["reading_minutes"], 2)

    def test_cli_stats(self):
        buffer = StringIO()
        with redirect_stdout(buffer):
            self.assertEqual(main(["stats", "Hi there. Bye!"]), 0)
        self.assertEqual(
            buffer.getvalue().splitlines(),
            ["words: 3", "characters: 12", "sentences: 2", "reading_minutes: 1"],
        )

    def test_cli_stats_defaults_to_empty_text(self):
        buffer = StringIO()
        with redirect_stdout(buffer):
            self.assertEqual(main(["stats"]), 0)
        self.assertEqual(
            buffer.getvalue().splitlines(),
            ["words: 0", "characters: 0", "sentences: 0", "reading_minutes: 0"],
        )


if __name__ == "__main__":
    unittest.main()
