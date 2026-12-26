---
description: Review current game changes
argument-hint: "[path or commit range]"
---
Review $ARGUMENTS (default: uncommitted changes) using the game-dev-best-practices review format.
Read-only: do not edit. Report findings with file and line.
Also run game-failure-prevention's scripts/risk_scan.py and check the changed code against its
failure classes.
