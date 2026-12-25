---
name: game-director
description: Use first for broad, vague or multi-part game requests - "make a game", "add a feature", "it feels wrong", "why is it slow", "get it ready for release" - and whenever it is unclear which game skill or agent applies.
---

# Route, build in playable steps, finish with proof

## 1. Know the project
Read `.claude/game-profile.md` if present; in an existing repo without one, run `/learn-game` first.
Otherwise detect: `project.godot` (Godot), `*.uproject` (Unreal), `ProjectSettings/ProjectVersion.txt`
(Unity), `package.json` with three / @babylonjs / playcanvas (web), `Cargo.toml` with bevy.
Keep the project's engine version; never upgrade it as a side effect.
New game: settle genre, core loop, view and platform first (references/genres.md has the
decisions and risks per genre).

## 2. Route (load only what the step needs)
| Request | Skill | Agent |
|---|---|---|
| Plan a game or a major system | game-architecture | game3d-architect |
| Unknown existing repo | learn-game-repo | game-repo-analyst |
| Movement, animation, weapons, cameras | fps-character-animation, game-architecture (camera-input) | fps-character-animator |
| Enemy behaviour, level generation, saves, multiplayer | game-architecture | game3d-architect |
| Model will not load or looks wrong | gltf-format + godot-gltf or web3d-gltf | gltf-loader-engineer |
| Godot gameplay code | godot-gltf (gameplay) | godot-3d-developer |
| Too slow or too large | game-dev-best-practices, gltf-asset-pipeline | asset-pipeline-optimizer |
| Shaders, particles, look | shaders-vfx | |
| HUD, menus, sound | game-ui-audio | |
| "Does it work?" | game-playtest | game-playtester |
| Review before merge | game-dev-best-practices | gltf-qa-reviewer |

Small fix: one skill, no agents. Delegate only large or independent work.

## 3. Define done before changing anything
Write 2-5 checks a player could observe: "W moves forward and the walk clip plays",
"the level loads in under 5 s", "no errors in the log". Vague goals ("feels better") become a
measurable change plus a human check.

## 4. Build in playable steps
One change, run, look, then the next. The game runs after every step. Ask before decisions
that are costly to reverse (engine, netcode model, save format, art pipeline).
When it "feels wrong", measure first: input-to-motion delay, speeds in m/s, jump height and
time, camera lag, frame time. Compare with the genre's usual values, change one value, replay.

## 5. Report with evidence
Checks passed or failed, what was run, screenshots or logs, and what was not tested.
Record decisions and open points in `.claude/game-profile.md` so the next session does not redo them.
