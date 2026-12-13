"""Shared helpers for the Obsidian agent board.

The task notes in vault/Tasks/*.md are the source of truth. Each note has a flat
YAML frontmatter block (key: value per line). Board.md is generated from those
notes in the format used by the Obsidian Kanban community plugin.

Standard library only, so it runs on a fresh WSL install with no pip installs.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VAULT = ROOT / "vault"
TASKS_DIR = VAULT / "Tasks"
RUNS_DIR = VAULT / "Runs"
BOARD_FILE = VAULT / "Board.md"
CONFIG_FILE = ROOT / "board.config.json"

# status -> lane title, in board order
LANES: list[tuple[str, str]] = [
    ("todo", "To do"),
    ("planning", "Planning (builder)"),
    ("needs-input", "Needs input (human)"),
    ("building", "Building (builder)"),
    ("ai-review", "AI review (reviewer)"),
    ("human-review", "Human review"),
    ("done", "Done"),
    ("blocked", "Blocked"),
]
LANE_TITLE = dict(LANES)
TITLE_TO_STATUS = {title.lower(): status for status, title in LANES}

# Moves a human may make by dragging a card in Obsidian (from -> allowed targets).
# Everything else is owned by the dispatcher and gets reverted.
HUMAN_MOVES: dict[str, set[str]] = {
    "needs-input": {"planning", "building", "todo", "blocked"},
    "human-review": {"done", "building", "todo", "blocked"},
    "blocked": {"todo", "planning", "building"},
    "done": {"todo"},
    "todo": {"blocked"},
}

TASK_ID_RE = re.compile(r"\[\[(TASK-\d+)")


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def load_config() -> dict:
    with open(CONFIG_FILE, encoding="utf-8") as f:
        return json.load(f)


@dataclass
class Task:
    path: Path
    meta: dict[str, str] = field(default_factory=dict)
    body: str = ""

    @property
    def id(self) -> str:
        return self.meta.get("id", self.path.stem)

    @property
    def status(self) -> str:
        return self.meta.get("status", "todo")

    @property
    def title(self) -> str:
        return self.meta.get("title", self.id)

    def save(self) -> None:
        lines = ["---"]
        for k, v in self.meta.items():
            lines.append(f"{k}: {v}".rstrip())
        lines.append("---")
        text = "\n".join(lines) + "\n" + self.body.lstrip("\n")
        self.path.write_text(text, encoding="utf-8")

    def log(self, message: str) -> None:
        """Append one line to the note's Activity log section."""
        entry = f"- {now()} · {message}"
        marker = "## Activity log"
        if marker in self.body:
            self.body = self.body.rstrip("\n") + "\n" + entry + "\n"
        else:
            self.body = self.body.rstrip("\n") + f"\n\n{marker}\n{entry}\n"


def parse_note(path: Path) -> Task:
    text = path.read_text(encoding="utf-8")
    meta: dict[str, str] = {}
    body = text
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            block = text[3:end]
            body = text[end + 4 :]
            for line in block.splitlines():
                if ":" in line and not line.strip().startswith("#"):
                    k, v = line.split(":", 1)
                    v = v.split(" #", 1)[0].strip()  # allow trailing comments
                    meta[k.strip()] = v
    return Task(path=path, meta=meta, body=body)


def reload(task: Task) -> Task:
    """Re-read a note from disk (an agent may have edited it)."""
    return parse_note(task.path)


def load_tasks() -> list[Task]:
    TASKS_DIR.mkdir(parents=True, exist_ok=True)
    return [parse_note(p) for p in sorted(TASKS_DIR.glob("TASK-*.md"))]


def card_line(task: Task) -> str:
    done = task.status == "done"
    parts = [f"[[{task.id}|{task.id} · {task.title}]]"]
    if task.meta.get("assignee") and task.status not in ("done",):
        parts.append(f"@{task.meta['assignee']}")
    pr = task.meta.get("pr", "")
    if pr.startswith("http"):
        num = pr.rstrip("/").rsplit("/", 1)[-1]
        parts.append(f"[PR #{num}]({pr})")
    running = task.meta.get("agent_running", "")
    if running:
        parts.append(f"⏳ {running} working")
    rounds = task.meta.get("review_rounds", "0")
    if rounds not in ("", "0"):
        parts.append(f"review round {rounds}")
    box = "[x]" if done else "[ ]"
    return f"- {box} " + " · ".join(parts)


def render_board(tasks: list[Task]) -> str:
    out = ["---", "", "kanban-plugin: basic", "", "---", ""]
    for status, title in LANES:
        out.append(f"## {title}")
        out.append("")
        for t in tasks:
            if t.status == status:
                out.append(card_line(t))
        out.append("")
        out.append("")
    out += [
        "%% kanban:settings",
        "```",
        json.dumps({"kanban-plugin": "basic", "lane-width": 270}),
        "```",
        "%%",
        "",
    ]
    return "\n".join(out)


def read_board_positions() -> dict[str, str]:
    """Return {task_id: status} from the lanes in Board.md as Obsidian left it."""
    if not BOARD_FILE.exists():
        return {}
    positions: dict[str, str] = {}
    lane: str | None = None
    for line in BOARD_FILE.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            lane = TITLE_TO_STATUS.get(line[3:].strip().lower())
            continue
        if lane and line.lstrip().startswith("- ["):
            m = TASK_ID_RE.search(line)
            if m:
                positions[m.group(1)] = lane
    return positions


def apply_human_moves(tasks: list[Task]) -> list[str]:
    """Turn card drags made in Obsidian into status changes, where allowed."""
    messages = []
    positions = read_board_positions()
    for t in tasks:
        lane = positions.get(t.id)
        if not lane or lane == t.status:
            continue
        if t.meta.get("agent_running"):
            continue  # never move a card while an agent is working on it
        if lane in HUMAN_MOVES.get(t.status, set()):
            old = t.status
            t.meta["status"] = lane
            t.meta["updated"] = now()
            t.log(f"human moved card: {LANE_TITLE[old]} → {LANE_TITLE[lane]}")
            t.save()
            messages.append(f"{t.id}: human move {old} -> {lane}")
        else:
            messages.append(
                f"{t.id}: ignored manual move {t.status} -> {lane} (agent-owned stage)"
            )
    return messages


def write_board(tasks: list[Task] | None = None) -> bool:
    tasks = tasks if tasks is not None else load_tasks()
    new = render_board(tasks)
    old = BOARD_FILE.read_text(encoding="utf-8") if BOARD_FILE.exists() else ""
    if new != old:
        BOARD_FILE.write_text(new, encoding="utf-8")
        return True
    return False


def set_status(task: Task, status: str, message: str, **extra: str) -> Task:
    task = reload(task)
    task.meta["status"] = status
    task.meta["updated"] = now()
    for k, v in extra.items():
        task.meta[k] = v
    task.log(message)
    task.save()
    write_board()
    return task
