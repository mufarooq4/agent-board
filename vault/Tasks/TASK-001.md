---
id: TASK-001
title: Add reading stats to textkit
status: done
assignee: builder
reviewer: reviewer
created: 2026-12-13
updated: 2026-12-13 18:34
pr: https://github.com/mufarooq4/agent-board/pull/1
branch: task/task-001
review_rounds: 1
agent_running:
worktree: /mnt/d/projects/agent-board/.worktrees/TASK-001
---
> [!info] How this note works
> You write the **Spec**. The builder fills **Plan**, **Open questions** and **Build notes**. The reviewer fills **Review**. The dispatcher keeps the frontmatter and the **Activity log** up to date. Watch progress on [[Board]].

## Spec
Rough idea: people want to know how long a piece of text takes to read.

- Add a `reading_stats(text)` function to textkit that returns a dict with `words`, `characters` (without spaces), `sentences` and `reading_minutes`.
- Reading speed: 200 words per minute. Round minutes up to a whole number, but 0 for empty text.
- Sentences end with `.`, `!` or `?`. Text with words but no ending punctuation still counts as 1 sentence.
- Add a `stats` subcommand to the CLI that prints the four numbers, one per line, like `words: 42`.
- Add tests, including empty text and multiple spaces.

## Plan
1. `textkit/core.py` — add `reading_stats(text) -> dict`: reuse `word_count` for `words`, count characters excluding all whitespace, count sentences by splitting on `[.!?]` and keeping chunks that contain a word (so trailing text without punctuation still counts, and text with no terminator is 1), and set `reading_minutes` to `ceil(words / 200)`, or `0` when `words == 0`.
2. `textkit/__init__.py` — export `reading_stats` in the import list and `__all__`.
3. `textkit/cli.py` — add a `stats` subcommand (`text` with default `""`) that calls `reading_stats` and prints `words:`, `characters:`, `sentences:`, `reading_minutes:` one per line, in that order.
4. `tests/test_core.py` — add tests for empty text (all zeros, including 0 minutes), words with no ending punctuation (1 sentence), several sentences, multiple spaces/newlines (ignored by the word and character counts), the 200 vs 201 word ceiling boundary, and a CLI test capturing stdout from `main(["stats", ...])`.
5. Assumptions (not questions): `characters` drops all whitespace, not just spaces; empty or whitespace-only text has 0 sentences; `reading_minutes` is whole minutes, 0 only when there are no words.
6. Check: `python3 -m unittest discover -s tests -v` plus manual CLI runs (`stats "Hi there. Bye!"`, empty string, extra spaces), then commit, push and open the PR in the build step.

## Open questions
None.

## Answers
_Human answers to open questions go here._

## Build notes
Implemented in `demo-app`:

- `textkit/core.py` — added `reading_stats(text) -> dict` returning `words` (reuses `word_count`), `characters` (non-whitespace chars), `sentences` (split on `[.!?]`, count chunks containing a word, so unterminated text counts as 1 and empty/whitespace-only text is 0) and `reading_minutes` (`ceil(words / 200)`, 0 when no words). Added `import math`.
- `textkit/__init__.py` — export `reading_stats` in the import list and `__all__`.
- `textkit/cli.py` — added `stats` subcommand with optional `text` (default `""`), printing `words:`, `characters:`, `sentences:`, `reading_minutes:` in that order.
- `tests/test_core.py` — added tests: empty/whitespace-only text, words without ending punctuation (1 sentence), multiple sentence terminators, multiple spaces/newlines ignored, the 200 vs 201 word ceiling, and two CLI tests capturing stdout (`stats` with text and with no text defaulting to zeros).

Test command and result:
```
cd demo-app && python3 -m unittest discover -s tests -v
Ran 11 tests in 0.003s

OK
```
Manual CLI runs confirmed `stats "Hi there. Bye!"`, empty string, extra spaces, and no-argument zero output, plus the 200/201-word boundary.

PR: https://github.com/mufarooq4/agent-board/pull/1

## Review
### Round 1

- Verdict: APPROVE
- Tests: `cd demo-app && python3 -m unittest discover -s tests -v` → 11 run, 11 passed, 0 failed.
- Checklist:
  - Spec met: yes — `reading_stats` returns all four keys, 200 wpm with `ceil` and 0 minutes when there are no words, unterminated text counts as 1 sentence, `stats` CLI prints the four lines in order, and `reading_stats` is exported in `textkit/__init__.py`.
  - Edge cases: yes — empty and whitespace-only text give all zeros; multiple spaces/newlines are ignored; 200 → 1 minute and 201 → 2 minutes; punctuation-only input gives 0 sentences/0 minutes. `"3.14"` counts 2 sentences, which follows the spec's literal definition of sentence terminators, so not a defect.
  - Tests: yes — 11/11 pass, including new tests for empty text, no-ending-punctuation, multiple sentences, whitespace, the 200/201 boundary, and both CLI cases capturing stdout.
  - Readability: yes — small pure functions following the existing `word_count` pattern; `import math` ordered before `re`.
- Nits (non-blocking, not required): `textkit/cli.py` docstring examples don't mention the new `stats` command; `README.md`'s layout line omits `reading_stats`.

## Human review
- [ ] Read the plan and review
- [ ] Checked the PR on GitHub
- [ ] Merged (card moves to Done by itself)

## Activity log
- 2026-12-13 · task created by human
- 2026-12-13 18:24 · assigned to @builder (reviewer @reviewer)
- 2026-12-13 18:24 · builder started (plan)
- 2026-12-13 18:25 · builder finished plan in 46s → PLANNED ([[Runs/TASK-001/20261213-182506-builder-plan|transcript]])
- 2026-12-13 18:25 · plan ready → Building
- 2026-12-13 18:25 · builder started (build)
- 2026-12-13 18:26 · builder finished build in 85s → PR_OPENED ([[Runs/TASK-001/20261213-182634-builder-build|transcript]])
- 2026-12-13 18:26 · PR ready → AI review
- 2026-12-13 18:26 · reviewer started (review)
- 2026-12-13 18:27 · reviewer finished review in 73s → APPROVE ([[Runs/TASK-001/20261213-182748-reviewer-review|transcript]])
- 2026-12-13 18:27 · reviewer approved → ready for human review
- 2026-12-13 18:34 · PR merged on GitHub → Done
