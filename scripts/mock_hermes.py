#!/usr/bin/env python3
"""Stand-in for `hermes` so the board flow can be tested with zero model calls.

Accepts the same shape of command the dispatcher sends:
    mock_hermes.py -p <profile> chat -Q -q "<prompt>"
Reads MODE / NOTE lines from the prompt, writes a fake section into the note,
and prints a RESULT line like a real agent would.
"""
import re
import sys
from pathlib import Path


def arg(flag):
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else ""


def replace_section(text: str, heading: str, content: str) -> str:
    pattern = re.compile(rf"(## {re.escape(heading)}\n)(.*?)(?=\n## |\Z)", re.S)
    if pattern.search(text):
        return pattern.sub(lambda m: m.group(1) + content.strip() + "\n", text, count=1)
    return text.rstrip() + f"\n\n## {heading}\n{content.strip()}\n"


prompt = arg("-q")
profile = arg("-p")
mode = re.search(r"^MODE:\s*(\w+)", prompt, re.M).group(1)
note = Path(re.search(r"^NOTE:\s*(.+)$", prompt, re.M).group(1).strip())
text = note.read_text(encoding="utf-8")

if mode == "plan":
    text = replace_section(text, "Plan", "1. (mock) Add function in demo-app/textkit/core.py\n2. (mock) Add tests")
    text = replace_section(text, "Open questions", "None.")
    note.write_text(text, encoding="utf-8")
    print(f"[{profile}] plan written\nRESULT: PLANNED")
elif mode == "build":
    text = replace_section(text, "Build notes", "(mock) Implemented and tests pass. PR opened.")
    note.write_text(text, encoding="utf-8")
    print(f"[{profile}] built\nRESULT: PR_OPENED https://github.com/example/agent-board/pull/1")
elif mode == "review":
    rnd = re.search(r"^ROUND:\s*(\d+)", prompt, re.M)
    rnd = int(rnd.group(1)) if rnd else 1
    verdict = "CHANGES" if rnd == 1 and "MOCK_CHANGES_FIRST" in text else "APPROVE"
    text = replace_section(text, "Review", f"(mock) Round {rnd}: {verdict}")
    note.write_text(text, encoding="utf-8")
    print(f"[{profile}] reviewed\nRESULT: {verdict}")
