---
name: game-failure-prevention
description: Use before a launch, patch or risky change, or after a serious bug, to check against known game failures: exploits, save loss, frame-rate bugs, bad launches.
---

# Learn from past failures

| Need | File |
|---|---|
| What happened to shipped games, the cause, the guard | references/case-studies.md |
| Rules and tests per failure class, incident write-up | references/prevention.md |
| Scan a Godot project and shell scripts for known patterns | `python3 scripts/risk_scan.py <project>` |

## Use
1. Run the scanner. Each finding is a place to read, not a proven bug.
2. Pick the failure classes the change touches (prevention.md) and name the test for each.
3. Report which were tested, which not. A clean scan proves only that these patterns are absent.
4. After an incident: add the case, a failing test, then the fix.
