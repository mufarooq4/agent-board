#!/usr/bin/env bash
# Checks that everything is ready for a real run.   bash scripts/doctor.sh   (add --live to also ping both agents)
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT" || exit 1
ok=0; bad=0
pass() { echo "  [ok]   $1"; ok=$((ok+1)); }
fail() { echo "  [FAIL] $1"; echo "         fix: $2"; bad=$((bad+1)); }

echo "Agent board doctor · $ROOT"
command -v python3 >/dev/null && pass "python3 $(python3 -V 2>&1 | cut -d' ' -f2)" || fail "python3 missing" "bash scripts/setup_wsl.sh"
command -v git >/dev/null && pass "git" || fail "git missing" "bash scripts/setup_wsl.sh"
command -v gh >/dev/null && pass "gh installed" || fail "gh missing" "bash scripts/setup_wsl.sh"
gh auth status >/dev/null 2>&1 && pass "gh logged in" || fail "gh not logged in" "gh auth login"
command -v hermes >/dev/null && pass "hermes on PATH" || fail "hermes not found" "bash scripts/setup_wsl.sh && source ~/.bashrc"
[ -d .git ] && pass "git repo" || fail "not a git repo" "bash scripts/setup_repo.sh"
git remote get-url origin >/dev/null 2>&1 && pass "remote: $(git remote get-url origin)" || fail "no GitHub remote" "bash scripts/setup_repo.sh"
git ls-remote --exit-code origin main >/dev/null 2>&1 && pass "main is on GitHub" || fail "main not pushed" "bash scripts/setup_repo.sh"
HH="${HERMES_HOME:-$HOME/.hermes}"
for p in builder reviewer; do
  [ -f "$HH/profiles/$p/SOUL.md" ] && pass "hermes profile '$p'" || fail "profile '$p' missing" "bash scripts/install_profiles.sh"
done
grep -q "kanban-plugin" vault/Board.md 2>/dev/null && pass "vault/Board.md" || fail "Board.md missing" "python3 scripts/sync_board.py"
(cd demo-app && python3 -m unittest discover -s tests >/dev/null 2>&1) && pass "demo-app tests pass" || fail "demo-app tests fail" "check demo-app/"

if [ "$1" = "--live" ]; then
  for p in builder reviewer; do
    out=$(timeout 180 hermes -p "$p" chat -Q -q "Reply with exactly: RESULT: OK" 2>&1 | tail -3)
    echo "$out" | grep -q "RESULT: OK" && pass "$p answers (model works)" || fail "$p did not answer: $out" "hermes -p $p model   (pick a :free model) / check OPENROUTER_API_KEY"
  done
fi

echo
echo "$ok ok, $bad to fix"
[ $bad -eq 0 ] && echo "Ready. Start the board with:  python3 scripts/dispatch.py"
