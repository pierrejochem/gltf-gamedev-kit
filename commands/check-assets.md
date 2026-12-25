---
description: Check GLB/glTF assets against budgets
argument-hint: "[folder]"
---
Use the gltf-asset-pipeline skill: run its scripts/check_assets.py on $ARGUMENTS (default: the project's
model folder) with budgets from `.claude/game-profile.md` or the skill's starting values. Report failures
and the fix for each. Do not modify source assets.
