# Agent board · Obsidian + Hermes

An Obsidian project board where two AI agents, running on the free and open-source **Hermes Agent** harness, take a task from rough spec to a reviewed GitHub pull request. A human gives the final sign-off.

- **Board:** an Obsidian vault (`vault/`). Each task is a markdown note, and its `status` field decides its lane on `Board.md` (Kanban plugin).
- **Agent 1 · builder** (Hermes profile `builder`): writes the plan, then codes in its own git worktree, runs tests and opens a PR.
- **Agent 2 · reviewer** (Hermes profile `reviewer`): reads the PR diff, runs the tests, comments on the PR, and approves or sends the task back.
- **Dispatcher** (`scripts/dispatch.py`): watches the board and starts the right Hermes profile for each stage. Agents write their work straight into the task note, so nothing is copy-pasted between apps.
- **Cost:** $0. Hermes (MIT), Obsidian, the Kanban plugin, Git, GitHub and `gh` are free, and the models come from the Nous Portal free tier built into Hermes.

```mermaid
flowchart LR
  H([Human]) -->|writes spec| T[To do]
  T --> P[Planning]
  P -->|questions| N[Needs input]
  N -->|human answers| B
  P --> B[Building]
  B --> R[AI review]
  R -->|changes| B
  R -->|approve| HR[Human review]
  HR -->|PR merged| D[Done]
  P -. hermes -p builder .- A1((builder))
  B -. hermes -p builder .- A1
  R -. hermes -p reviewer .- A2((reviewer))
```

## Repo layout
```
agent-board/
├─ vault/                 Obsidian vault (open this folder in Obsidian)
│  ├─ Board.md            Kanban board, generated from the task notes
│  ├─ Home.md             how the board works
│  ├─ Tasks/TASK-001.md   the real task used in the demo
│  ├─ Agents/             one note per agent: role, profile, inputs, outputs
│  ├─ Runs/               transcript of every agent run (created automatically)
│  └─ Templates/Task.md   template for new tasks
├─ profiles/              SOUL.md (identity + rules) for each Hermes profile
├─ prompts/               plan.md, build.md, review.md: the step prompts the dispatcher sends
├─ scripts/
│  ├─ dispatch.py         the state machine: status → hermes -p <profile>
│  ├─ board.py            note parsing, board rendering, card-drag handling
│  ├─ sync_board.py       rebuild Board.md by hand
│  ├─ new_task.py         create a task note from the template
│  ├─ install_profiles.sh create the builder and reviewer Hermes profiles
│  ├─ setup_wsl.sh        install git, gh, python3, Hermes in WSL
│  ├─ setup_repo.sh       git init + create and push the GitHub repo
│  ├─ doctor.sh           readiness check (add --live to ping both agents)
│  ├─ prepare_deck.py     pull run data into the presentation
│  └─ mock_hermes.py      fake agent for testing the flow with zero model calls
├─ docs/                  presentation.html (+ build-pdf.ps1), screenshots/
├─ demo-app/              small Python codebase the agents work on (textkit)
└─ board.config.json      Hermes command, flags, profiles, poll interval
```

---

## Setup (Windows 11 + WSL2, about 30 minutes)

Hermes runs inside WSL (Ubuntu). Obsidian runs on Windows. Both use the same folder: `D:\projects\agent-board`, which WSL sees as `/mnt/d/projects/agent-board`.

### 1. Tools in WSL
Open the **Ubuntu** terminal:
```bash
cd /mnt/d/projects/agent-board
bash scripts/setup_wsl.sh      # git, python3, GitHub CLI, Hermes Agent
source ~/.bashrc
```

### 2. GitHub login and repo
```bash
gh auth login                  # GitHub.com → HTTPS → Yes (authenticate git) → Login with a web browser
bash scripts/setup_repo.sh     # git init, first commit, creates github.com/<you>/agent-board and pushes
```
The builder opens its PRs against this repo's `main`, so this step has to happen before the first real run.

### 3. Free model
Hermes installs with the **Nous Portal free tier** already selected, so no API key is needed. (Optional: OpenRouter's free models work too. Create a key at openrouter.ai → Keys and add it per profile, see step 5.)

### 4. Check Hermes
```bash
hermes chat -Q -q "Reply with exactly: hello from hermes"
```

### 5. Create the two agents
```bash
cd /mnt/d/projects/agent-board
bash scripts/install_profiles.sh
hermes -p builder  chat -Q -q "Reply with exactly: RESULT: PLANNED"
hermes -p reviewer chat -Q -q "Reply with exactly: RESULT: APPROVE"
```
The script clones your working default profile (model and key) into `builder` and `reviewer`, copies in each `SOUL.md`, and points the bundled `obsidian` skill at the vault.

If an agent reports "No API key found for provider 'openrouter'", run `hermes -p builder model` (or `-p reviewer`) and pick **Nous · free tier**. You may need to approve a one-time login link in the browser.
To put one agent on OpenRouter instead: `echo "OPENROUTER_API_KEY=sk-or-..." >> ~/.hermes/profiles/builder/.env`, then `hermes -p builder model` → OpenRouter → a `:free` model.

Then check everything at once (`--live` sends one tiny request to each agent):
```bash
bash scripts/doctor.sh --live
```

### 6. Obsidian
1. Install Obsidian from https://obsidian.md (free).
2. **Open folder as vault** → `D:\projects\agent-board\vault`.
3. **Settings → Community plugins → Turn on community plugins → Browse** → search **Kanban** → Install → Enable.
4. **Settings → Core plugins → Templates** → on. Under its options, set the template folder to `Templates`.
5. Open `Board.md`. If it shows as plain text, use the **⋯** menu → **Open as kanban board**.

### 7. Rehearse with mock agents (no model calls)
```bash
python3 scripts/new_task.py "Rehearsal" "Just testing the board"      # creates TASK-002
python3 scripts/dispatch.py --mock --until-idle --only TASK-002
```
Watch the card move across the board in Obsidian. When you're done, delete `Tasks/TASK-002.md` and `Runs/TASK-002` in Obsidian, then run `python3 scripts/sync_board.py`.

---

## The real run (TASK-001)

1. Screenshot the board with **TASK-001** in **To do**, plus the task note (the spec).
2. Start the dispatcher and leave it running:
   ```bash
   cd /mnt/d/projects/agent-board
   python3 scripts/dispatch.py
   ```
3. Watch Obsidian. Take a screenshot each time the card changes lane. Each agent run takes a few minutes, and the card shows `⏳ builder working` while an agent runs.
   - **Planning:** the builder fills **Plan** and **Open questions** in the note.
   - If the card goes to **Needs input**, write answers under **Answers** and drag the card to **Building**.
   - **Building:** the builder codes in `.worktrees/TASK-001`, runs the tests, pushes, and opens a PR.
   - **AI review:** the reviewer comments on the PR and fills **Review**. If it asks for changes, the card goes back to Building once (at most 2 rounds).
   - **Human review:** your turn.
4. Open the PR on GitHub, read the reviewer's comment, and merge it. Within about 20 seconds the card moves to **Done** by itself. You can also drag it there.
5. Save the board state to the repo:
   ```bash
   git pull
   git add -A
   git commit -m "Board state after TASK-001"
   git push
   ```

Every agent run is saved under `vault/Runs/TASK-001/` with its prompt, command and output, and each entry in the task's **Activity log** links to it.

## Presentation (PDF)
- Save screenshots in `docs/screenshots/` with the names listed in `docs/screenshots/README.md`.
- `python3 scripts/prepare_deck.py` fills the deck with real run data: repo URL, PR link, review verdict, activity timeline.
- In PowerShell: `powershell -ExecutionPolicy Bypass -File D:\projects\agent-board\docs\build-pdf.ps1` → `docs\Agent-Board-Presentation.pdf`. You can also open `docs/presentation.html` in Chrome and use Ctrl+P → Save as PDF (margins: none, background graphics: on).

---

## How it fits together
| Piece | Where | Role |
|---|---|---|
| Task note | `vault/Tasks/*.md` | Single source of truth. Frontmatter holds status, assignee, PR, rounds. Body holds spec, plan, build notes, review and activity log. |
| Board | `vault/Board.md` | Generated from the notes. The Kanban plugin renders it. |
| Dispatcher | `scripts/dispatch.py` | Every 20 s it applies allowed card drags, picks the next task and runs `hermes -p <profile> --yolo chat -Q -s obsidian -q "<prompt>"`, reads the final `RESULT:` line, and moves the card. |
| Hermes profiles | `~/.hermes/profiles/{builder,reviewer}` | Separate agents, each with its own SOUL.md, memory and sessions. Both use the free Nous Portal tier. |
| Prompts | `prompts/*.md` | Tell the agent which note section to fill and which `RESULT:` tokens it may return. |
| Git worktree | `.worktrees/TASK-xxx` | Isolated checkout per task, so the agent never changes the main checkout or the vault. |
| GitHub | PR + comments | Where the builder hands off to the reviewer, and the reviewer to the human. |

**Card drags in Obsidian:** humans may drag Needs input → Building, Human review → Done (or back to Building), and Blocked → To do. A drag into an agent-owned lane is reverted on the next pass, and the reason is printed in the dispatcher log.

## Cost
| Item | Cost |
|---|---|
| Hermes Agent (MIT, open source) | $0 |
| Models: Nous Portal free tier (built into Hermes) | $0 |
| Obsidian + Kanban community plugin | $0 |
| Git, GitHub (public repo), GitHub CLI | $0 |
| Python standard library (no pip packages) | $0 |
| **Total** | **$0** |

## Troubleshooting
| Symptom | Fix |
|---|---|
| `429` or "rate limit" in a transcript | The OpenRouter free tier allows only a limited number of requests per day. Wait, or switch one profile to another free provider: `hermes -p reviewer model` (for example Nous Portal free tier). |
| `unrecognized arguments: --yolo` | Remove `"--yolo"` from `global_args` in `board.config.json`. YOLO is also set through `HERMES_YOLO_MODE`. |
| Error about skill `obsidian` | Set `"skills": []` in `board.config.json`. The prompts already give absolute paths. |
| Card in **Blocked** | Read the task's Activity log and the latest transcript in `Runs/`. Fix the cause, then drag the card to **To do** or **Building**. |
| `git worktree add failed` | `git worktree prune`, then delete `.worktrees/TASK-xxx` and let the dispatcher retry. |
| Board doesn't refresh | `python3 scripts/sync_board.py`, or close and reopen `Board.md`. |

## Hosted board (GitHub Pages)
Live, read-only copy of the board: **https://mufarooq4.github.io/agent-board/**

`scripts/export_site.py` turns the vault into a static site (board, task notes, run transcripts, agent notes, presentation). `.github/workflows/pages.yml` runs it and deploys to GitHub Pages on every push to `main`, so the hosted board updates whenever the board state is pushed. Preview locally:
```bash
python3 scripts/export_site.py && python3 -m http.server -d site 8000
```
One-time setup: `gh auth refresh -s workflow` (lets git push workflow files), then `gh api -X POST repos/<you>/agent-board/pages -f build_type=workflow`.
