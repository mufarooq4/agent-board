MODE: plan
TASK: {task_id}
NOTE: {note_path}
REPO: {repo_root}

You are the "{profile}" agent on an Obsidian project board. This step is PLANNING ONLY. Do not write or change any code.

1. Read the task note at {note_path}. The human's request is under "## Spec".
2. Look at the code in {repo_root}/demo-app (start with README.md, then textkit/ and tests/).
3. Edit the task note (and nothing else):
   - Under "## Plan", replace "_pending_" with a short numbered plan: which files change, which functions you add, which tests you add, and how you will check the result. Keep it under 15 lines.
   - Under "## Open questions", replace "_pending_" with questions that truly block the work. If nothing blocks you, write "None." Make sensible assumptions for small details and list them in the plan instead of asking.
4. Do not touch the YAML frontmatter, the "## Activity log" section, or any other file. Never edit Board.md.

When you are done, your final line must be exactly one of:
RESULT: PLANNED
RESULT: QUESTIONS
