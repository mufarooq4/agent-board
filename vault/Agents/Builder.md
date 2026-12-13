---
agent: builder
hermes_profile: builder
lanes: Planning, Building
---
# Builder

**Job:** turns a rough spec into a plan, then into working code and a pull request.

| | |
|---|---|
| Hermes profile | `builder` (`~/.hermes/profiles/builder/`) |
| Identity | `profiles/builder/SOUL.md` in the repo |
| Started by | `scripts/dispatch.py` → `hermes -p builder chat -Q -q "<prompt>"` |
| Prompts | `prompts/plan.md`, `prompts/build.md` |
| Reads | the task note, `demo-app/` |
| Writes | task note sections **Plan**, **Open questions**, **Build notes**; code in its own git worktree; a GitHub PR |
| Tools | file + terminal tools, `git`, `gh`, bundled `obsidian` skill |
| Finishes with | `RESULT: PLANNED` / `QUESTIONS` / `PR_OPENED <url>` / `FAILED <reason>` |

Hands off to [[Reviewer]].
