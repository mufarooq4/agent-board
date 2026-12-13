#!/usr/bin/env bash
# Turns this folder into a git repo and publishes it to your GitHub as "agent-board".
# Needs `gh auth login` done first.   bash scripts/setup_repo.sh
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if ! gh auth status >/dev/null 2>&1; then
  echo "GitHub CLI is not logged in. Run:  gh auth login   (GitHub.com > HTTPS > Yes > Login with a web browser)"
  exit 1
fi
gh auth setup-git

if [ -z "$(git config --global user.name)" ]; then
  read -r -p "Your name for git commits: " n; git config --global user.name "$n"
fi
if [ -z "$(git config --global user.email)" ]; then
  read -r -p "Your email for git commits (same as GitHub): " e; git config --global user.email "$e"
fi

[ -d .git ] || git init -b main
git config core.fileMode false
git config core.autocrlf input
git add -A
git commit -m "Agent board: Obsidian vault, Hermes profiles, dispatcher, demo app" || echo "(nothing new to commit)"
git branch -M main

if git remote get-url origin >/dev/null 2>&1; then
  git push -u origin main
else
  gh repo create agent-board --public --source . --remote origin --push \
    --description "Obsidian project board where two Hermes agents (builder + reviewer) take a task from spec to reviewed PR. Free tools only."
fi
echo
echo "Repo: $(gh repo view --json url -q .url)"
