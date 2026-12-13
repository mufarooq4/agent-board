#!/usr/bin/env bash
# One-time install inside WSL (Ubuntu): git, python3, curl, GitHub CLI, Hermes Agent.
#   cd /mnt/d/projects/agent-board && bash scripts/setup_wsl.sh
set -e

echo "== apt packages =="
sudo apt-get update -y
sudo apt-get install -y git python3 curl wget

if ! command -v gh >/dev/null 2>&1; then
  echo "== GitHub CLI =="
  if ! sudo apt-get install -y gh; then
    # official GitHub CLI apt repo
    sudo mkdir -p -m 755 /etc/apt/keyrings
    out=$(mktemp)
    wget -nv -O "$out" https://cli.github.com/packages/githubcli-archive-keyring.gpg
    sudo tee /etc/apt/keyrings/githubcli-archive-keyring.gpg < "$out" > /dev/null
    sudo chmod go+r /etc/apt/keyrings/githubcli-archive-keyring.gpg
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" \
      | sudo tee /etc/apt/sources.list.d/github-cli.list > /dev/null
    sudo apt-get update -y
    sudo apt-get install -y gh
  fi
fi

if ! command -v hermes >/dev/null 2>&1 && [ ! -x "$HOME/.local/bin/hermes" ]; then
  echo "== Hermes Agent =="
  echo "(If the installer opens a setup wizard, you can skip it; you'll set the model in the next step.)"
  curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash
fi

echo
echo "Done. Now run:  source ~/.bashrc"
python3 --version; git --version; gh --version | head -1
