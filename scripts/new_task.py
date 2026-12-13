#!/usr/bin/env python3
"""Create a task note from the template and put it on the board.

    python3 scripts/new_task.py "Add reading stats" "Rough spec text..."
    python3 scripts/new_task.py "Title" --spec-file spec.md --assignee builder
"""
import argparse
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import board  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("title")
ap.add_argument("spec", nargs="?", default="")
ap.add_argument("--spec-file")
ap.add_argument("--assignee", default="builder")
ap.add_argument("--reviewer", default="reviewer")
a = ap.parse_args()

spec = Path(a.spec_file).read_text(encoding="utf-8") if a.spec_file else a.spec
nums = [int(m.group(1)) for p in board.TASKS_DIR.glob("TASK-*.md") if (m := re.match(r"TASK-(\d+)", p.stem))]
task_id = f"TASK-{(max(nums) + 1) if nums else 1:03d}"

template = (board.VAULT / "Templates" / "Task.md").read_text(encoding="utf-8")
text = (template.replace("id: {{title}}", f"id: {task_id}")
        .replace("title: Short task title", f"title: {a.title}")
        .replace("{{date}}", date.today().isoformat())
        .replace("assignee: builder", f"assignee: {a.assignee}")
        .replace("reviewer: reviewer", f"reviewer: {a.reviewer}")
        .replace("_Write the rough spec here._", spec.strip() or "_Write the rough spec here._"))
path = board.TASKS_DIR / f"{task_id}.md"
path.write_text(text, encoding="utf-8")
board.write_board()
print(f"created {path.relative_to(board.ROOT)}")
