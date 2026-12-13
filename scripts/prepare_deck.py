#!/usr/bin/env python3
"""Fill docs/deck-data.js with real data from the run (repo URL, PR, review verdict, timeline).

    python3 scripts/prepare_deck.py            # uses TASK-001
    python3 scripts/prepare_deck.py TASK-003
"""
import html
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import board  # noqa: E402

task_id = sys.argv[1] if len(sys.argv) > 1 else "TASK-001"
task = board.parse_note(board.TASKS_DIR / f"{task_id}.md")


def repo_url() -> str:
    r = subprocess.run(["git", "remote", "get-url", "origin"], cwd=board.ROOT, capture_output=True, text=True)
    url = r.stdout.strip()
    m = re.match(r"git@github\.com:(.+?)(\.git)?$", url)
    if m:
        return f"https://github.com/{m.group(1)}"
    return re.sub(r"\.git$", "", url)


def section(name: str) -> str:
    m = re.search(rf"## {re.escape(name)}\n(.*?)(?=\n## |\Z)", task.body, re.S)
    return m.group(1).strip() if m else ""


review = section("Review")
verdicts = re.findall(r"Verdict:?\**\s*:?\s*\**\s*(APPROVE|CHANGES)", review, re.I)
log = [l[2:].strip() for l in section("Activity log").splitlines() if l.startswith("- ")]
log = [re.sub(r"\s*\(\[\[.*?\]\]\)", "", l) for l in log]  # drop transcript wikilinks

runs = list((board.RUNS_DIR / task_id).glob("*.md")) if (board.RUNS_DIR / task_id).exists() else []
secs = 0
for r in runs:
    m = re.search(r"^seconds:\s*(\d+)", r.read_text(encoding="utf-8"), re.M)
    secs += int(m.group(1)) if m else 0

data = {
    "repo_url": html.escape(repo_url() or ""),
    "pr_url": html.escape(task.meta.get("pr", "")),
    "review_verdict": (verdicts[-1].upper() if verdicts else ("APPROVE" if task.status in ("human-review", "done") else "")),
    "review_rounds": task.meta.get("review_rounds", ""),
    "runs": str(len(runs)),
    "agent_minutes": f"{secs / 60:.1f}" if runs else "",
    "timeline": [html.escape(l) for l in log[-16:]],
    "status": task.status,
}
out = board.ROOT / "docs" / "deck-data.js"
out.write_text("window.DECK = " + json.dumps(data, indent=2, ensure_ascii=False) + ";\n", encoding="utf-8")
print(f"wrote {out.relative_to(board.ROOT)}")
for k, v in data.items():
    if k != "timeline":
        print(f"  {k}: {v or '(empty)'}")
print(f"  timeline: {len(data['timeline'])} entries")
