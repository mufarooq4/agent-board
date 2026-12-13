#!/usr/bin/env python3
"""Rebuild vault/Board.md from the task notes (and apply any allowed card drags first)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import board  # noqa: E402

for msg in board.apply_human_moves(board.load_tasks()):
    print(msg)
changed = board.write_board()
print("Board.md updated" if changed else "Board.md already up to date")
