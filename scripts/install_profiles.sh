#!/usr/bin/env bash
# Creates the two Hermes profiles (builder, reviewer) and installs their SOUL.md files.
# Run once, after `hermes` itself works with a free model:  bash scripts/install_profiles.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
HH="${HERMES_HOME:-$HOME/.hermes}"

declare -A DESC=(
  [builder]="Plans tasks from the Obsidian board and builds them in a git worktree, then opens a PR."
  [reviewer]="Reviews PRs from the Obsidian board: reads the diff, runs tests, approves or requests changes."
)

for p in builder reviewer; do
  if [ -d "$HH/profiles/$p" ]; then
    echo "profile $p already exists, updating SOUL.md"
  else
    # --clone copies config.yaml, .env (API keys) and skills from the default profile
    hermes profile create "$p" --clone --description "${DESC[$p]}" \
      || hermes profile create "$p" --clone
  fi
  cp "$ROOT/profiles/$p/SOUL.md" "$HH/profiles/$p/SOUL.md"

  # tell the bundled obsidian skill where the vault is
  envf="$HH/profiles/$p/.env"
  touch "$envf"
  if grep -q '^OBSIDIAN_VAULT_PATH=' "$envf"; then
    sed -i "s#^OBSIDIAN_VAULT_PATH=.*#OBSIDIAN_VAULT_PATH=$ROOT/vault#" "$envf"
  else
    echo "OBSIDIAN_VAULT_PATH=$ROOT/vault" >> "$envf"
  fi
done

echo
hermes profile list
echo
echo "Done. Optional: put the reviewer on a different provider (for example Nous Portal free tier)"
echo "so the two agents do not share one OpenRouter daily quota:"
echo "  hermes -p reviewer model"
