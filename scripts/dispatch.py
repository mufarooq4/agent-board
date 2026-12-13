#!/usr/bin/env python3
"""Dispatcher: watches the Obsidian board and hands each task to the right Hermes agent.

    status        who acts                 what happens
    todo          dispatcher               assigns the task, moves it to planning
    planning      builder  (hermes -p)     writes the plan + open questions in the note
    needs-input   human                    answers questions, drags card to Building
    building      builder  (hermes -p)     codes in a git worktree, runs tests, opens a PR
    ai-review     reviewer (hermes -p)     reviews the PR diff, runs tests, verdict
    human-review  human                    merges the PR (card moves to Done automatically)
    done / blocked

The dispatcher only owns the state machine. Agents do the work and write it into the
task note themselves; they report the outcome on a final `RESULT: ...` line.

Usage:
    python3 scripts/dispatch.py            # loop forever (Ctrl+C to stop)
    python3 scripts/dispatch.py --once     # one pass, then exit
    python3 scripts/dispatch.py --mock     # use scripts/mock_hermes.py, no model calls, no git/gh
"""
from __future__ import annotations

import argparse
import os
import re
import shlex
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import board  # noqa: E402
from board import ROOT, RUNS_DIR, Task, load_config, load_tasks, reload, set_status, write_board  # noqa: E402

PROMPTS = ROOT / "prompts"
RESULT_RE = re.compile(r"^\s*\**RESULT:?\**\s*:?\s*([A-Z_]+)\s*(.*)$", re.MULTILINE)
PR_URL_RE = re.compile(r"https://github\.com/[^\s)]+/pull/\d+")


def sh(cmd: list[str], cwd: Path | None = None, check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=check)


# --------------------------------------------------------------------------- agents

def render_prompt(name: str, values: dict[str, str]) -> str:
    text = (PROMPTS / f"{name}.md").read_text(encoding="utf-8")
    for k, v in values.items():
        text = text.replace("{" + k + "}", v)
    return text


def run_agent(cfg: dict, profile: str, mode: str, task: Task, prompt: str, mock: bool) -> tuple[str, str, Path]:
    """Run one Hermes profile on one prompt. Returns (RESULT token, rest of line, transcript path)."""
    if mock:
        cmd = [sys.executable, str(ROOT / "scripts" / "mock_hermes.py"), "-p", profile, "chat", "-Q", "-q", prompt]
    else:
        cmd = [cfg["hermes_bin"], "-p", profile, *cfg.get("global_args", []), "chat", *cfg.get("chat_args", [])]
        for skill in cfg.get("skills", []):
            cmd += ["-s", skill]
        cmd += ["-q", prompt]

    task = set_status(task, task.status, f"{profile} started ({mode})", agent_running=profile)
    started = time.time()
    try:
        env = {**os.environ, **cfg.get("env", {}), "OBSIDIAN_VAULT_PATH": str(board.VAULT)}
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, env=env,
                              stdin=subprocess.DEVNULL, timeout=cfg.get("agent_timeout_seconds", 1500))
        out, err, code = proc.stdout, proc.stderr, proc.returncode
    except subprocess.TimeoutExpired as e:
        out, err, code = (e.stdout or "") if isinstance(e.stdout, str) else "", "TIMEOUT", -1
    elapsed = int(time.time() - started)

    # Save a transcript into the vault so every agent run is visible in Obsidian.
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir = RUNS_DIR / task.id
    run_dir.mkdir(parents=True, exist_ok=True)
    transcript = run_dir / f"{stamp}-{profile}-{mode}.md"
    n = 2
    while transcript.exists():
        transcript = run_dir / f"{stamp}-{profile}-{mode}-{n}.md"
        n += 1
    shown_cmd = " ".join(shlex.quote(c) for c in cmd[:-1]) + " -q <prompt below>"
    transcript.write_text(
        f"---\ntask: {task.id}\nprofile: {profile}\nmode: {mode}\nexit_code: {code}\nseconds: {elapsed}\n---\n"
        f"# {task.id} · {profile} · {mode}\n\nBack to [[{task.id}]]\n\n"
        f"## Command\n```\n{shown_cmd}\n```\n\n## Prompt\n```\n{prompt.strip()}\n```\n\n"
        f"## Agent output\n```\n{out.strip()}\n```\n\n## stderr\n```\n{err.strip()[-4000:]}\n```\n",
        encoding="utf-8",
    )

    matches = RESULT_RE.findall(out)
    token, rest = (matches[-1][0], matches[-1][1].strip()) if matches else ("NO_RESULT", "")
    # clear the running badge
    t = reload(task)
    t.meta["agent_running"] = ""
    t.save()
    rel = transcript.relative_to(board.VAULT).with_suffix("").as_posix()
    set_status(t, t.status, f"{profile} finished {mode} in {elapsed}s → {token} ([[{rel}|transcript]])")
    return token, rest, transcript


# --------------------------------------------------------------------------- git helpers

def ensure_worktree(cfg: dict, task: Task, mock: bool) -> tuple[Path, str]:
    branch = f"task/{task.id.lower()}"
    wt = ROOT / ".worktrees" / task.id
    if mock:
        wt.mkdir(parents=True, exist_ok=True)
        return wt, branch
    if wt.exists():
        return wt, branch
    wt.parent.mkdir(parents=True, exist_ok=True)
    base = cfg.get("base_branch", "main")
    has_branch = sh(["git", "rev-parse", "--verify", "--quiet", branch], cwd=ROOT).returncode == 0
    if has_branch:
        res = sh(["git", "worktree", "add", str(wt), branch], cwd=ROOT)
    else:
        res = sh(["git", "worktree", "add", "-b", branch, str(wt), base], cwd=ROOT)
    if res.returncode != 0:
        raise RuntimeError(f"git worktree add failed: {res.stderr.strip()}")
    return wt, branch


def find_pr(branch: str, cwd: Path) -> str:
    res = sh(["gh", "pr", "list", "--head", branch, "--state", "all", "--json", "url", "-q", ".[0].url"], cwd=cwd)
    return res.stdout.strip() if res.returncode == 0 else ""


def open_pr_fallback(cfg: dict, task: Task, wt: Path, branch: str) -> str:
    """If the builder committed but did not open a PR, push and open it ourselves."""
    base = cfg.get("base_branch", "main")
    ahead = sh(["git", "rev-list", "--count", f"{base}..{branch}"], cwd=wt).stdout.strip()
    if not ahead or ahead == "0":
        return ""
    sh(["git", "push", "-u", "origin", branch], cwd=wt)
    body = f"Automated PR for {task.id}. Plan and build notes live in the task note `vault/Tasks/{task.id}.md`."
    res = sh(["gh", "pr", "create", "--base", base, "--head", branch,
              "--title", f"{task.id}: {task.title}", "--body", body], cwd=wt)
    m = PR_URL_RE.search(res.stdout + res.stderr)
    return m.group(0) if m else ""


def pr_state(pr: str) -> str:
    res = sh(["gh", "pr", "view", pr, "--json", "state", "-q", ".state"], cwd=ROOT)
    return res.stdout.strip() if res.returncode == 0 else ""


# --------------------------------------------------------------------------- stages

def common_values(task: Task) -> dict[str, str]:
    return {
        "task_id": task.id,
        "title": task.title,
        "note_path": str(task.path),
        "repo_root": str(ROOT),
        "vault": str(board.VAULT),
    }


def stage_todo(cfg, task, mock):
    assignee = task.meta.get("assignee") or cfg["profiles"]["builder"]
    reviewer = task.meta.get("reviewer") or cfg["profiles"]["reviewer"]
    set_status(task, "planning", f"assigned to @{assignee} (reviewer @{reviewer})",
               assignee=assignee, reviewer=reviewer)


def stage_planning(cfg, task, mock):
    profile = task.meta.get("assignee") or cfg["profiles"]["builder"]
    prompt = render_prompt("plan", {**common_values(task), "profile": profile})
    token, rest, _ = run_agent(cfg, profile, "plan", task, prompt, mock)
    if token == "PLANNED":
        set_status(task, "building", "plan ready → Building")
    elif token == "QUESTIONS":
        set_status(task, "needs-input", "open questions → waiting for a human answer")
    else:
        set_status(task, "blocked", f"planning ended without a clear result ({token} {rest})")


def stage_building(cfg, task, mock):
    profile = task.meta.get("assignee") or cfg["profiles"]["builder"]
    try:
        wt, branch = ensure_worktree(cfg, task, mock)
    except RuntimeError as e:
        set_status(task, "blocked", str(e))
        return
    values = {**common_values(task), "profile": profile, "worktree": str(wt), "branch": branch,
              "base": cfg.get("base_branch", "main"), "pr": task.meta.get("pr", "") or "none yet"}
    prompt = render_prompt("build", values)
    token, rest, _ = run_agent(cfg, profile, "build", task, prompt, mock)

    pr = ""
    m = PR_URL_RE.search(rest)
    if m:
        pr = m.group(0)
    if not mock:
        pr = pr or find_pr(branch, wt) or task.meta.get("pr", "")
        if not pr and token != "FAILED":
            pr = open_pr_fallback(cfg, task, wt, branch)
            if pr:
                set_status(task, task.status, "dispatcher opened the PR (builder committed but did not open one)")
    elif token == "PR_OPENED" and not pr:
        pr = "https://github.com/example/agent-board/pull/1"

    if token == "PR_OPENED" or (pr and token != "FAILED"):
        set_status(task, "ai-review", f"PR ready → AI review", pr=pr, branch=branch, worktree=str(wt))
    else:
        set_status(task, "blocked", f"build failed: {rest or token}", branch=branch)


def stage_review(cfg, task, mock):
    profile = task.meta.get("reviewer") or cfg["profiles"]["reviewer"]
    wt = task.meta.get("worktree") or str(ROOT / ".worktrees" / task.id)
    rounds = int(task.meta.get("review_rounds", "0") or 0) + 1
    values = {**common_values(task), "profile": profile, "worktree": wt,
              "pr": task.meta.get("pr", ""), "round": str(rounds)}
    prompt = render_prompt("review", values)
    token, rest, _ = run_agent(cfg, profile, "review", task, prompt, mock)
    if token == "APPROVE":
        set_status(task, "human-review", "reviewer approved → ready for human review", review_rounds=str(rounds))
    elif token == "CHANGES":
        if rounds >= cfg.get("max_review_rounds", 2):
            set_status(task, "blocked", f"changes still requested after {rounds} rounds → needs a human",
                       review_rounds=str(rounds))
        else:
            set_status(task, "building", f"reviewer requested changes → back to Building (round {rounds})",
                       review_rounds=str(rounds))
    else:
        set_status(task, "blocked", f"review ended without a verdict ({token})", review_rounds=str(rounds))


def stage_human_review(cfg, task, mock):
    pr = task.meta.get("pr", "")
    if mock or not pr.startswith("http"):
        return
    if pr_state(pr) == "MERGED":
        set_status(task, "done", "PR merged on GitHub → Done")


STAGES = {
    "todo": stage_todo,
    "planning": stage_planning,
    "building": stage_building,
    "ai-review": stage_review,
    "human-review": stage_human_review,
}


def tick(cfg: dict, mock: bool, only: str = "") -> bool:
    """One pass. Returns True if an agent-owned stage did something."""
    tasks = load_tasks()
    for msg in board.apply_human_moves(tasks):
        print(f"[{board.now()}] {msg}")
    tasks = load_tasks()
    write_board(tasks)
    acted = False
    for task in tasks:
        if only and task.id != only:
            continue
        if task.meta.get("agent_running"):
            # stale badge from a crashed run; clear it
            task.meta["agent_running"] = ""
            task.save()
        stage = STAGES.get(task.status)
        if not stage:
            continue
        before = task.status
        print(f"[{board.now()}] {task.id}: {before}")
        stage(cfg, task, mock)
        after = reload(task).status
        if after != before:
            acted = True
            print(f"[{board.now()}] {task.id}: {before} -> {after}")
            break  # one transition per tick keeps the board easy to follow live
    write_board()
    return acted


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true", help="single pass then exit")
    ap.add_argument("--mock", action="store_true", help="use mock agents, no model calls, no git/gh")
    ap.add_argument("--until-idle", action="store_true", help="loop until nothing moves, then exit")
    ap.add_argument("--only", default="", help="only process this task id, e.g. TASK-002")
    args = ap.parse_args()
    cfg = load_config()
    print(f"agent-board dispatcher · vault {board.VAULT} · {'MOCK' if args.mock else 'hermes'}")
    while True:
        acted = tick(cfg, args.mock, args.only)
        if args.once or (args.until_idle and not acted):
            break
        if not acted:
            time.sleep(cfg.get("poll_seconds", 20))


if __name__ == "__main__":
    main()
