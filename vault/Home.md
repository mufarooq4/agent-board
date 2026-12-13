# Agent board

One shared board for humans and AI agents. Open [[Board]] to see every task and where it is.

## How work flows
| Lane | Who acts | What happens |
|---|---|---|
| To do | Human | Writes a rough spec in a task note and assigns it (`assignee: builder`) |
| Planning (builder) | [[Builder]] | Reads the spec and code, writes a plan and open questions into the note |
| Needs input (human) | Human | Answers open questions under **Answers**, then drags the card to Building |
| Building (builder) | [[Builder]] | Codes in its own git worktree, runs tests, opens a GitHub PR |
| AI review (reviewer) | [[Reviewer]] | Reads the PR diff, runs tests, comments on the PR, approves or asks for changes |
| Human review | Human | Reads everything, merges the PR on GitHub |
| Done | — | Moves here by itself once the PR is merged |
| Blocked | Human | Something failed, or review asked for changes twice; read the Activity log |

## Where things live
- `Tasks/` – one note per task. The note's frontmatter `status` decides its lane.
- `Runs/` – a transcript of every agent run (prompt, command, output), linked from each task's Activity log.
- `Agents/` – what each agent does and how it is wired to Hermes.
- `Templates/Task.md` – template for new tasks.

## Rules of the board
- Agents write only into the task note sections they own. Nothing is copy-pasted between apps.
- The dispatcher owns the agent lanes. If you drag a card into an agent lane by hand, it is moved back.
- You can drag cards in Obsidian for the human moves: Needs input → Building, Human review → Done or back to Building, Blocked → To do.
