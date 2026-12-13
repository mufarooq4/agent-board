---
agent: reviewer
hermes_profile: reviewer
lanes: AI review
---
# Reviewer

**Job:** checks the builder's pull request against the spec before a human sees it.

| | |
|---|---|
| Hermes profile | `reviewer` (`~/.hermes/profiles/reviewer/`) |
| Identity | `profiles/reviewer/SOUL.md` in the repo |
| Started by | `scripts/dispatch.py` → `hermes -p reviewer chat -Q -q "<prompt>"` |
| Prompt | `prompts/review.md` |
| Reads | the task note, the PR diff (`gh pr diff`), test results |
| Writes | task note section **Review**; a comment on the PR |
| Never | writes feature code, pushes, or merges |
| Finishes with | `RESULT: APPROVE` or `RESULT: CHANGES` |

`APPROVE` sends the card to **Human review**. `CHANGES` sends it back to [[Builder]] (max 2 rounds, then **Blocked**).
