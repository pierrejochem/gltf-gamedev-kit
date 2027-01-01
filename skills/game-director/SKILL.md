---
name: game-director
description: Use first for broad or vague game requests (make a game, it feels wrong, it is slow, ship it) or if unsure of the skill.
---

# Route, build in playable steps, finish with proof

**Golden rule: research instead of guessing.** Unsure of a fact, API or version? Use research-first; if nothing settles it, say unknown.

## 1. Know the project
Read `.claude/game-profile.md` if present; in an existing repo without one, run `/learn-game` first.
Otherwise detect: `project.godot` (Godot), `*.uproject` (Unreal), `ProjectSettings/ProjectVersion.txt`
(Unity), `package.json` with three / @babylonjs / playcanvas (web), `Cargo.toml` with bevy.
Keep the project's engine version; never upgrade it as a side effect.
New game: settle genre, core loop, view and platform first (references/genres.md has the
decisions and risks per genre), then set pillars with game-design-pillars.

## 2. Route (load only what the step needs)
| Request | Skill | Agent |
|---|---|---|
| Plan a game or a major system | game-architecture | game3d-architect |
| Design pillars, feature cuts, design review | game-design-pillars | game-designer |
| Core loop, mechanics, balance | (this skill: references/genres.md), game-design-pillars | game-designer |
| Buildings, walls, floating objects, holes | game-architecture (buildings) | level-designer |
| Missing or unsure knowledge | research-first | (any) |
| Unknown existing repo | learn-game-repo | game-repo-analyst |
| Weapons, shooter animation, cameras | fps-character-animation | fps-character-animator |
| Walking, blending, foot sliding, NPC motion | character-motion | character-motion-animator |
| Multiplayer | game-architecture (netcode) | netcode-engineer |
| Levels, maps, open world | game-architecture (level-design, open-world) | level-designer |
| Bots and enemy AI | game-architecture (ai, bots) | game-ai-engineer |
| Model will not load or looks wrong | gltf-format + the engine skill | gltf-loader-engineer |
| Godot / web gameplay code | godot-gltf / web3d-gltf | godot-3d-developer / web3d-developer |
| Unity or Unreal import | unity-unreal-gltf | unity-unreal-developer |
| Slow, stutters | game-performance | performance-engineer |
| Models too large | gltf-asset-pipeline | asset-pipeline-optimizer |
| New models, rigs, textures | 3d-modeling, pbr-materials | 3d-model-artist |
| Blender export, LODs, shaders, look | blender-pipeline, shaders-vfx | technical-artist |
| HUD, menus, sound, accessibility, languages | game-ui-audio, game-accessibility | ui-audio-designer |
| Build, ship, store | game-release | release-engineer |
| "Does it work?" | game-playtest | game-playtester |
| Before launch, after a bad bug | game-failure-prevention | gltf-qa-reviewer |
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
