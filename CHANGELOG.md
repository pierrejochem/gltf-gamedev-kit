# Changelog

## 1.19.0
- Buildings: `building_check.py` finds floating parts, holes and slits in a GLB, `wall_boxes()` builds
  walls with openings from closed solids, and `references/buildings.md` holds the construction rules.
- Limits: it cannot see a wholly missing wall, gaps over 5 cm or skinned meshes; not yet run on a real game.

## 1.18.0
- New skill `research-first` and a golden rule in `game-director` and every agent: research instead of
  guessing, name the source, say what stays unknown. `validate_kit.py` fails if the rule is missing.
- Limit: not yet tested on how reliably Claude follows it.

## 1.17.0
From pages linked in https://github.com/Roobyx/awesome-game-design (a selection, not every link).
- `game-design-pillars`: design document sections, feature questions, player motivations.
- More accessibility checks, a clearer level-design process order and four new failure classes.

## 1.16.0
- `game-design-pillars`: new reference on the hook, success rules, actions and time, probabilities,
  rewards, power creep, endgame, open worlds and feedback. Ideas from Andrew Dowell, "A practical guide
  to Game Design", in the kit's own words; the probability formulas are the kit's addition.

## 1.15.0
- New skill `game-design-pillars`: write pillars, filter features against them, review a game on eight
  design principles. Ideas from Carles Homs, "A Short Guide To Game Design", in the kit's own words.
- `game-designer` preloads it; `game-director`, `game-architecture` and `game3d-architect` point to it.
- Limit: not yet tried on a real game.

## 1.14.0
- New skill `kit-learning`: `trace_check.py` reads a trace of a running game and checks `floating`,
  `drift`, `doors`, `fire` and `motion`; each reads PASS, FAIL or NOT TESTED.
- Trace recorders: `godot_trace.gd` for Godot 4, and `TraceRecorder.kt`, a plain Kotlin class that the
  game connects to its engine itself.
- New commands `/kit-retro` (save faults from a game as lessons) and `/kit-improve` (propose rules and
  checks from lessons; nothing changes without approval).
- First four rules: floating props, door behaviour, flames on their fuel, natural movement.
- Limits: the movement check was tested only on synthetic walk cycles; the Godot recorder was tested on
  test scenes, not on a real game; sliding doors are not judged; `doors` does not test whether the
  player can pass through; `fire` does not look at smoke. A pass does not show that it looks real.

## 1.13.0
- Viewer: Blender-style Layout workspace with outliner, properties tabs, Wire/Solid/Material/Render
  shading, face, normal and UV checks, overlays, selection outline and navigation gizmo.
- Viewer: click to select; move, rotate and scale with G/R/S, axis lock, typed values and undo. Edits are
  preview-only and never change the file.
- Viewer: keyframe timeline with frame stepping, reverse play, frame range and fps.
- Play mode is now its own tab; phones stack the panels under the view.

## 1.12.0
Based on a full read of the glTF 2.0 specification and its JSON schemas.
- `glbtool.py check` now tests the specification's MUST rules (new `gltf_check.py`) and warns on the main
  SHOULD rules; before, it caught only common faults.
- Fix: a GLB with a second JSON or BIN chunk, or a misplaced BIN chunk, is rejected.
- Fix: URIs are cleaned as the specification recommends before the folder check.
- `gltf_math.py`: `decompose`, `view_matrix`, `front_face_ccw`, with new test vectors.
- References: document, accessor, morph, skin, material, camera, animation and URI rules filled in.
  Corrected: a GLB chunk may be longer than its buffer's `byteLength` by any padding, never shorter.

## 1.11.0
- New agent `3d-model-artist`.
- New skill `3d-modeling`: `make_character.py` builds a rigged humanoid GLB (high-poly, baked maps,
  game mesh, finger and eye bones, idle and range-of-motion clips).
- New skill `pbr-materials`: `make_material.py` writes seamless PBR sets for eight surfaces.
- `make_prop.py` builds crate, barrel and rock with baked detail; `render_model.py` checks them lit.
- `scanned_assets.py` fetches CC0 textures, models and HDRIs from Poly Haven; `photo_to_pbr.py` turns a
  photo into a seamless PBR set. Characters and props accept either as a material.
- CI runs the self-tests with Blender's Python module.

## 1.10.1
- Viewer: the CesiumMan sample is replaced by GDQuest's Mannequiny (CC BY 4.0).
- Fix: a model opened after moving around no longer loads away from the character.
- Fix: Blender-style `.l`/`.r` bone names are recognised; short jump fragments are not used as the
  jump; a missing walk clip is generated even when the rig has a run.
- Fix: generated clips now blend with the file's own clips instead of fighting them, and keep its
  standing pose.

## 1.10.0
- Viewer: two sample models (Khronos Fox and CesiumMan, under their own licences), pinch zoom and
  a closer camera for upright characters.
- Viewer: jumps with crouch, flight pose and landing; two-bone IK keeps the feet planted; legs of
  four-legged rigs fold; the body leans into starts, stops and turns; tails follow through.
- Viewer: humanoids missing only an idle or jump clip get one generated; CesiumMan's numbered
  joints are recognised.

## 1.9.0
- New skills: `game-performance` (`frametime.py`, `perf_probe.gd`), `blender-pipeline` (headless
  check, LOD, collision and export script), `unity-unreal-gltf`, `game-release` (with a Godot
  export workflow), `game-accessibility` (`loc_check.py`).
- New skill `game-failure-prevention`: case studies of shipped bugs, prevention rules and
  `risk_scan.py`; used by `/review-game` and `/release-check`.
- New agents: performance, netcode, level design, game AI, technical art, game design, UI and
  audio, release, Unity and Unreal. New commands `/profile` and `/release-check`.
- Website prompts page: templates for one agent and for a team, examples grouped by topic with
  done checks, file ownership and stop points; the validator checks that every agent and command
  appears.
- `game-director` routes to all of them; shorter skill descriptions. About 1,300 tokens per
  session (was about 920).

## 1.8.0
- Viewer: idle, walk and run blend by speed with synced gait phase, feet matched to ground speed,
  acceleration, strafe and back clips when the file has them, and generated clips for humanoid rigs
  that have no walk or run.
- New skill `character-motion` with `scripts/motion.py` (speed, stride and foot plant of each clip)
  and new agent `character-motion-animator`.

## 1.7.0
- Open world: `world_streamer.gd` loads grid cells around the player in the background, frees far
  ones, keeps changed cell state for saves and can shift the origin by whole cells. New reference
  `game-architecture/references/open-world.md`.

## 1.6.0
- Multiplayer: the host can own a player; the server buffers inputs and applies one per tick;
  snapshots at a fixed rate; `net_spawner.gd` creates players on every side; the interpolator
  adapts its delay and glides after gaps. Network test now runs a server, a mover and a watcher
  as separate processes, dedicated and hosted, also under lag.
- Website is generated by `tools/build_site.py`; the validator fails when the site, the README
  version or the counts fall behind.
- Skill selection cases in `tools/evals/`; releases are published from version tags.

## 1.5.0
Website in `docs/` (GitHub Pages) with overview, example prompts, test report and a live model
viewer. README reduced to install, first steps and links.

## 1.4.2
Example prompts for single agents and for agent teams, plugin icon, richer plugin metadata.

## 1.4.1
Tested what was untested: trial runs of /learn-game, the playtester and the Godot developer agent;
Babylon.js, PlayCanvas and WGSL examples run in Chrome; network test under lag and loss
(lag_proxy.py); bot and matchmaking simulations. Fixes for everything those tests found.

## 1.4.0
Multiplayer operations, level design, bots and engine comparison; tested netcode, bot and level
analysis code; Godot network and bot scripts; always-on token cost reduced by a quarter.

## 1.3.0
Review pass: verified Godot tooling (godot_playtest.py), tested algorithm libraries for AI,
procedural generation, camera, saves, shading, UI and audio; Godot gameplay scripts; CI in Godot.

## 1.2.0
game-director, game-playtest, shaders-vfx and game-ui-audio skills; commands; validator.

## 1.1.0
Game development best practices skill.

## 1.0.0
glTF format and runtime skills, Godot and web engine skills, asset pipeline, shooter character
animation, game architecture, /learn-game, model viewer, installer.
