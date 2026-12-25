---
name: game-director
description: Use first for broad or unclear game requests - "make a game", "add a feature", "why does it feel wrong", "get it ready for release". Detects the project, picks the skills and agents needed and sets what "done" means.
---

# Route, then finish with proof

## 1. Know the project
Read `.claude/game-profile.md` if present. Otherwise detect: `project.godot` (Godot), `*.uproject`
(Unreal), `ProjectSettings/ProjectVersion.txt` (Unity), `package.json` (web), `Cargo.toml` (Bevy).
Keep the project's engine version; never upgrade it as a side effect.

## 2. Route (load only what the step needs)
| Request | Skill | Agent |
|---|---|---|
| Plan a game or major system | game-architecture | game3d-architect |
| Unknown existing repo | learn-game-repo | game-repo-analyst |
| Movement, animation, weapons | fps-character-animation | fps-character-animator |
| Model will not load or looks wrong | gltf-format + engine skill | gltf-loader-engineer |
| Too slow or too large | game-dev-best-practices, gltf-asset-pipeline | asset-pipeline-optimizer |
| Shaders, particles, look | shaders-vfx | |
| HUD, menus, sound | game-ui-audio | |
| "Does it work?" | game-playtest | game-playtester |
| Review before merge | game-dev-best-practices | gltf-qa-reviewer |

Small fix: one skill, no agents. Delegate only for large or independent work.

## 3. Define done before changing anything
Write 2-5 observable checks ("W moves forward and the walk clip plays").

## 4. Build in playable steps
Change, run, look, then continue. Ask before decisions that are costly to reverse.

## 5. Report with evidence
Checks passed or failed, what was run, screenshots or logs, what was not tested.
