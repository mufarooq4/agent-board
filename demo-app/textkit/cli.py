"""Command line entry point.

    python3 -m textkit.cli slug "Hello, World!"
    python3 -m textkit.cli words "some text here"
"""
import argparse
import sys

from .core import reading_stats, slugify, word_count


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="textkit", description="Small text utilities.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_slug = sub.add_parser("slug", help="make a URL slug")
    p_slug.add_argument("text")

    p_words = sub.add_parser("words", help="count words")
    p_words.add_argument("text")

    p_stats = sub.add_parser("stats", help="count words, characters, sentences and reading minutes")
    p_stats.add_argument("text", nargs="?", default="")

    args = parser.parse_args(argv)
    if args.command == "slug":
        print(slugify(args.text))
    elif args.command == "words":
        print(word_count(args.text))
    elif args.command == "stats":
        stats = reading_stats(args.text)
        print(f"words: {stats['words']}")
        print(f"characters: {stats['characters']}")
        print(f"sentences: {stats['sentences']}")
        print(f"reading_minutes: {stats['reading_minutes']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
