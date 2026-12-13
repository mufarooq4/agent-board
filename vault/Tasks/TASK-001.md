---
id: TASK-001
title: Add reading stats to textkit
status: todo
assignee: builder
reviewer: reviewer
created: 2026-12-13
updated:
pr:
branch:
review_rounds: 0
agent_running:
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
_pending_

## Open questions
_pending_

## Answers
_Human answers to open questions go here._

## Build notes
_pending_

## Review
_pending_

## Human review
- [ ] Read the plan and review
- [ ] Checked the PR on GitHub
- [ ] Merged (card moves to Done by itself)

## Activity log
- 2026-12-13 · task created by human
