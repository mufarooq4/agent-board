#!/usr/bin/env python3
"""Export the Obsidian vault as a static, read-only website (for GitHub Pages).

    python3 scripts/export_site.py            # writes ./site
    python3 -m http.server -d site 8000       # preview at http://localhost:8000

Pages: the Kanban board (index.html), every task note, every agent run transcript,
the agent notes, Home, and the presentation (deck/). Standard library only.
"""
from __future__ import annotations

import html
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import board  # noqa: E402

ROOT = board.ROOT
VAULT = board.VAULT
OUT = ROOT / "site"

# ----------------------------------------------------------------- page index
# vault-relative path without .md  ->  site-relative html path
PAGES: dict[str, str] = {}


def page_url(rel_no_ext: str) -> str:
    return rel_no_ext.replace(" ", "-") + ".html"


def index_pages() -> None:
    for md in VAULT.rglob("*.md"):
        rel = md.relative_to(VAULT).with_suffix("").as_posix()
        if rel.startswith(".obsidian") or rel.startswith("Templates/") or rel == "Board":
            continue
        PAGES[rel] = page_url(rel)
    PAGES["Board"] = "index.html"


def resolve(target: str) -> str | None:
    target = target.split("#")[0].strip()
    if target in PAGES:
        return PAGES[target]
    for rel, url in PAGES.items():  # Obsidian resolves by file name too
        if rel.rsplit("/", 1)[-1] == target:
            return url
    return None


def rel_link(from_url: str, to_url: str) -> str:
    depth = from_url.count("/")
    return "../" * depth + to_url


# ----------------------------------------------------------------- markdown
def inline(text: str, here: str) -> str:
    codes: list[str] = []

    def keep_code(m):
        codes.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00{len(codes) - 1}\x00"

    text = re.sub(r"`([^`]+)`", keep_code, text)
    text = html.escape(text, quote=False)

    def wiki(m):
        target, _, alias = m.group(1).partition("|")
        url = resolve(target)
        label = html.escape(alias or target.rsplit("/", 1)[-1])
        return f'<a href="{rel_link(here, url)}">{label}</a>' if url else label

    text = re.sub(r"!?\[\[([^\]]+)\]\]", wiki, text)
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"(?<![\"'=>])(https://github\.com/[^\s<)]+)", r'<a href="\1">\1</a>', text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<![\w*])\*([^*\s][^*]*)\*(?!\w)", r"<i>\1</i>", text)
    text = re.sub(r"(?<![\w])_([^_\s][^_]*)_(?![\w])", r"<i>\1</i>", text)
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], text)


def md_to_html(md: str, here: str) -> str:
    lines = md.splitlines()
    out: list[str] = []
    i = 0
    list_stack: list[str] = []

    def close_lists():
        while list_stack:
            out.append(f"</{list_stack.pop()}>")

    while i < len(lines):
        line = lines[i]
        if line.strip().startswith("```"):
            close_lists()
            buf = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            out.append("<pre><code>" + html.escape("\n".join(buf)) + "</code></pre>")
            i += 1
            continue
        if line.startswith(">"):
            close_lists()
            buf = []
            while i < len(lines) and lines[i].startswith(">"):
                buf.append(lines[i][1:].lstrip())
                i += 1
            title = ""
            m = re.match(r"\[!(\w+)\]\s*(.*)", buf[0]) if buf else None
            if m:
                title = f'<div class="callout-title">{inline(m.group(2) or m.group(1), here)}</div>'
                buf = buf[1:]
            out.append(f'<blockquote class="callout">{title}{inline(" ".join(buf), here)}</blockquote>')
            continue
        if line.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|?$", lines[i + 1]):
            close_lists()
            head = [c.strip() for c in line.strip().strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            t = "<table><tr>" + "".join(f"<th>{inline(h, here)}</th>" for h in head) + "</tr>"
            for r in rows:
                t += "<tr>" + "".join(f"<td>{inline(c, here)}</td>" for c in r) + "</tr>"
            out.append(t + "</table>")
            continue
        m = re.match(r"^(#{1,4})\s+(.*)", line)
        if m:
            close_lists()
            n = len(m.group(1)) + 1
            out.append(f"<h{n}>{inline(m.group(2), here)}</h{n}>")
            i += 1
            continue
        m = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)", line)
        if m:
            kind = "ol" if m.group(2)[0].isdigit() else "ul"
            depth = len(m.group(1).replace("\t", "  ")) // 2 + 1
            while len(list_stack) > depth:
                out.append(f"</{list_stack.pop()}>")
            while len(list_stack) < depth:
                list_stack.append(kind)
                out.append(f"<{kind}>")
            item = m.group(3)
            box = re.match(r"\[( |x)\]\s*(.*)", item)
            if box:
                checked = "checked" if box.group(1) == "x" else ""
                item_html = f'<input type="checkbox" disabled {checked}> {inline(box.group(2), here)}'
            else:
                item_html = inline(item, here)
            out.append(f"<li>{item_html}</li>")
            i += 1
            continue
        if not line.strip():
            close_lists()
            i += 1
            continue
        close_lists()
        buf = [line]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#|>|```|\||\s*([-*]|\d+\.)\s)", lines[i]):
            buf.append(lines[i])
            i += 1
        out.append(f"<p>{inline(' '.join(buf), here)}</p>")
    close_lists()
    return "\n".join(out)


def split_frontmatter(text: str) -> tuple[list[tuple[str, str]], str]:
    meta: list[tuple[str, str]] = []
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            for l in text[3:end].splitlines():
                if ":" in l:
                    k, v = l.split(":", 1)
                    meta.append((k.strip(), v.strip()))
            return meta, text[end + 4 :]
    return meta, text


# ----------------------------------------------------------------- layout
CSS = """
*{box-sizing:border-box}body{margin:0;font-family:-apple-system,"Segoe UI",Inter,Arial,sans-serif;background:#0f1420;color:#e6e9ef;line-height:1.55}
a{color:#8ab4ff}header{padding:14px 24px;border-bottom:1px solid #222a3a;display:flex;gap:18px;align-items:center;flex-wrap:wrap;background:#121826}
header b{font-size:17px}header nav a{margin-right:14px;text-decoration:none}header .meta{margin-left:auto;color:#8a94a8;font-size:13px}
main{padding:24px}.doc{max-width:900px;margin:0 auto}
.lanes{display:grid;grid-template-columns:repeat(8,minmax(150px,1fr));gap:10px;overflow-x:auto;padding-bottom:12px}.lane{min-height:120px;background:#171e2c;border:1px solid #232c3d;border-radius:10px;padding:10px}
.lane h3{margin:2px 4px 10px;font-size:14px;display:flex;justify-content:space-between}.lane h3 span{color:#8a94a8;font-weight:400}
.lane.agent{border-top:3px solid #8b7cf6}.lane.human{border-top:3px solid #e0a23b}.lane.done{border-top:3px solid #2bd4a4}.lane.blocked{border-top:3px solid #e5534b}
.card{background:#1f2738;border:1px solid #2c3750;border-radius:8px;padding:10px;margin-bottom:8px;font-size:13.5px}.card a.t{font-weight:600;text-decoration:none;display:block;margin-bottom:6px}
.tag{display:inline-block;font-size:11.5px;padding:1px 7px;border-radius:99px;background:#2a3550;color:#c7d2ea;margin:2px 4px 0 0}.tag.run{background:#4a3a12;color:#ffd27a}
.legend{color:#8a94a8;font-size:13px;margin:4px 0 18px}table{border-collapse:collapse;width:100%;margin:10px 0 18px;font-size:14px}
th,td{border:1px solid #2a3346;padding:6px 9px;text-align:left;vertical-align:top}th{background:#1a2132}
pre{background:#0a0e16;border:1px solid #232c3d;border-radius:8px;padding:12px;overflow:auto;font-size:12.5px;max-height:560px}code{font-family:Consolas,"Cascadia Mono",monospace;font-size:.92em}
p code,li code,td code{background:#1d2535;padding:1px 5px;border-radius:4px}.callout{border-left:3px solid #8ab4ff;background:#151c2a;margin:12px 0;padding:10px 14px;border-radius:0 8px 8px 0}
.callout-title{font-weight:600;margin-bottom:4px}.props td:first-child{color:#8a94a8;width:160px}h2{border-bottom:1px solid #232c3d;padding-bottom:4px;margin-top:28px}
footer{color:#6f7a90;font-size:12.5px;padding:20px 24px;border-top:1px solid #222a3a;margin-top:30px}
"""


def shell(title: str, here: str, body: str, stamp: str, repo: str) -> str:
    r = lambda u: rel_link(here, u)  # noqa: E731
    nav = (f'<nav><a href="{r("index.html")}">Board</a><a href="{r(PAGES.get("Home", "index.html"))}">How it works</a>'
           f'<a href="{r("deck/presentation.html")}">Presentation</a>'
           + (f'<a href="{repo}">GitHub repo</a>' if repo else "") + "</nav>")
    return (f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>{html.escape(title)} · Agent board</title><style>{CSS}</style></head><body>"
            f"<header><b>Agent board</b>{nav}<span class='meta'>Read-only snapshot of the Obsidian vault · updated {stamp}</span></header>"
            f"<main>{body}</main><footer>Obsidian + Hermes agent board by Muhammad Umar Farooq. Generated from the vault by scripts/export_site.py.</footer></body></html>")


def lane_class(status: str) -> str:
    if status in ("planning", "building", "ai-review"):
        return "agent"
    if status in ("needs-input", "human-review", "todo"):
        return "human"
    return status


def render_board(tasks, stamp, repo) -> str:
    here = "index.html"
    cols = []
    for status, title in board.LANES:
        cards = []
        for t in [t for t in tasks if t.status == status]:
            tags = []
            if t.meta.get("assignee") and status != "done":
                tags.append(f"<span class='tag'>@{html.escape(t.meta['assignee'])}</span>")
            pr = t.meta.get("pr", "")
            if pr.startswith("http"):
                tags.append(f"<a class='tag' href='{html.escape(pr)}'>PR #{pr.rstrip('/').rsplit('/', 1)[-1]}</a>")
            if t.meta.get("agent_running"):
                tags.append(f"<span class='tag run'>⏳ {html.escape(t.meta['agent_running'])} working</span>")
            if t.meta.get("review_rounds", "0") not in ("", "0"):
                tags.append(f"<span class='tag'>review round {t.meta['review_rounds']}</span>")
            url = PAGES.get(f"Tasks/{t.path.stem}", "#")
            cards.append(f"<div class='card'><a class='t' href='{url}'>{t.id} · {html.escape(t.title)}</a>{''.join(tags)}</div>")
        n = len(cards)
        cols.append(f"<div class='lane {lane_class(status)}'><h3>{title}<span>{n}</span></h3>{''.join(cards)}</div>")
    legend = ("<div class='legend'>Purple top = agent-owned lane (Hermes profiles <b>builder</b> / <b>reviewer</b>) · "
              "amber = human · green = done · red = blocked. Click a card to open its task note, with the plan, build notes, review and activity log.</div>")
    return shell("Board", here, "<h1 style='margin-top:0'>Board</h1>" + legend + f"<div class='lanes'>{''.join(cols)}</div>", stamp, repo)


def render_note(md_path: Path, here: str, stamp: str, repo: str) -> str:
    meta, body = split_frontmatter(md_path.read_text(encoding="utf-8"))
    props = ""
    if meta:
        rows = "".join(f"<tr><td>{html.escape(k)}</td><td>{inline(v, here) if v else '<span style=color:#6f7a90>—</span>'}</td></tr>" for k, v in meta)
        props = f"<table class='props'>{rows}</table>"
    title = md_path.stem
    h1 = "" if re.match(r"^\s*#\s", body) else f"<h1>{html.escape(title)}</h1>"
    return shell(title, here, f"<div class='doc'>{h1}{props}{md_to_html(body, here)}</div>", stamp, repo)


def repo_url() -> str:
    import subprocess
    r = subprocess.run(["git", "remote", "get-url", "origin"], cwd=ROOT, capture_output=True, text=True)
    url = r.stdout.strip()
    m = re.match(r"git@github\.com:(.+?)(\.git)?$", url)
    return f"https://github.com/{m.group(1)}" if m else re.sub(r"\.git$", "", url)


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    index_pages()
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    repo = repo_url()
    (OUT / "index.html").write_text(render_board(board.load_tasks(), stamp, repo), encoding="utf-8")
    for rel, url in PAGES.items():
        if rel == "Board":
            continue
        dest = OUT / url
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(render_note(VAULT / f"{rel}.md", url, stamp, repo), encoding="utf-8")
    docs = ROOT / "docs"
    if docs.exists():
        shutil.copytree(docs, OUT / "deck", ignore=shutil.ignore_patterns("*.ps1", "README.md"))
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    print(f"site written to {OUT.relative_to(ROOT)}/ ({len(PAGES)} pages)")


if __name__ == "__main__":
    main()
