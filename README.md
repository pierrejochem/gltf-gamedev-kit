<p align="center"><img src="assets/banner.svg" alt="glTF Game Dev Kit" width="100%"></p>
<p align="center">
<a href="https://github.com/pierrejochem/gltf-gamedev-kit/actions/workflows/validate.yml"><img src="https://github.com/pierrejochem/gltf-gamedev-kit/actions/workflows/validate.yml/badge.svg" alt="validate"></a>
<img src="https://img.shields.io/badge/version-1.4.2-7c5cff" alt="version 1.4.2">
<img src="https://img.shields.io/badge/license-MIT-ffb547" alt="MIT license">
<img src="https://img.shields.io/badge/Claude%20Code-plugin-ff5e8a" alt="Claude Code plugin">
</p>

Claude Code skills and agents for 3D game development around glTF 2.0 / GLB.
Baseline: Godot 4.8, three.js 0.188, Babylon.js 9.40, PlayCanvas 2.25 (December 2026).

<p align="center"><img src="assets/preview.png" alt="Model viewer: third person, first person and inspect views" width="100%"></p>
<p align="center"><sub>The included model viewer with its built-in test mannequin: third person, first person, inspect.</sub></p>

## Install

**As a plugin** (inside Claude Code):

```
/plugin marketplace add pierrejochem/gltf-gamedev-kit
/plugin install gltf-gamedev-kit@gltf-gamedev-kit
```
Commands then carry the plugin name: `/gltf-gamedev-kit:learn-game`.

**With the script** (macOS, Linux):

```bash
git clone https://github.com/pierrejochem/gltf-gamedev-kit
cd gltf-gamedev-kit
./install.sh                      # for your user
./install.sh --project ~/my-game  # or for one project
```
It never deletes: replaced files go to `.claude/backup-gltf-kit/`. Also `--dry-run`, `--uninstall`.
Use one of the two ways, not both.

Needs Python 3 for the helper scripts.

## Commands
| Command | Does |
|---|---|
| `/learn-game` | writes a profile of your game repo |
| `/playtest` | runs the game and reports with screenshots |
| `/review-game` | read-only review of your changes |
| `/check-assets` | checks GLB files against budgets |

## Agents
| Agent | For |
|---|---|
| game3d-architect | maps, physics, netcode, budgets, milestones |
| fps-character-animator | first/third person, locomotion, aim, IK |
| game-repo-analyst | learn an existing game repo |
| gltf-loader-engineer | loaders and renderers in any language |
| godot-3d-developer | Godot 4 |
| web3d-developer | three.js, Babylon.js, PlayCanvas |
| asset-pipeline-optimizer | smaller, faster models |
| gltf-qa-reviewer | read-only review |
| game-playtester | runs the game, drives input, reports with screenshots (cannot edit files) |

## Skills
| Skill | Covers |
|---|---|
| game-director | entry point: detects the project, routes, defines done; decisions and usual values per genre |
| game-playtest | proof that it works: Godot project check and smoke run, browser smoke test |
| shaders-vfx | lighting and colour math, effect recipes, Godot / three.js / WGSL syntax, tested shading code |
| game-ui-audio | HUD, scaling, focus, markers, accessibility; mixing, 3D sound, music; tested math |
| gltf-format | GLB/glTF structure, extensions, inspection tool, meshopt decoder |
| gltf-runtime | math, animation, skinning, culling, shading, loader |
| game-dev-best-practices | code, game feel, accessibility, performance, testing, release |
| game-architecture | engines compared, multiplayer (netcode, matchmaking, servers, anti-cheat), level design, maps, physics, AI, bots, procedural generation, camera and input, saves; tested algorithms |
| fps-character-animation | shooter animation and reference algorithms |
| learn-game-repo | `/learn-game` writes `.claude/game-profile.md` |
| godot-gltf | import, suffixes, runtime API, and gameplay scripts tested in Godot (controller, animation blending, hitscan, multiplayer with prediction, bot navigation, saves, loading, audio) |
| web3d-gltf | web engines and the model preview page |
| gltf-asset-pipeline | compression, budgets, CI budget check (triangles, draw calls, textures, joints, clips) |

## Example prompts
Skills load by themselves when a request matches. Name an agent when you want that specialist,
and say what "done" looks like.

### One specialist at a time
| Goal | Prompt |
|---|---|
| Get to know a project | `/learn-game` |
| Plan a game | `Use the game3d-architect agent: plan a 4v4 arena shooter for the browser. Engine choice, netcode model, tick rate, bandwidth per player, and milestones that are each playable.` |
| Pick an engine | `We are three people making a stylized co-op game for PC and Switch. Godot, Unity or Unreal? Give the deciding factors and a one-week prototype to settle it.` |
| Character movement | `Use the godot-3d-developer agent: add first-person movement to player.tscn with the kit's controller, jump height 1.2 m, then playtest it.` |
| Animation | `Use the fps-character-animator agent: my character's feet slide when strafing. Blend idle, walk and run by speed and fix the sliding.` |
| Multiplayer | `Make this a 2-player online game with a dedicated server. My own player must feel instant at 150 ms ping. Prove it with the lag proxy.` |
| Bots | `Add bots that fill empty slots, with easy, normal and hard levels. They must use the same input path as players. Show win rates between the levels.` |
| Level design | `Here is my blockout as a top-down grid. Check sightlines, time to first contact, chokepoints and spawn safety, and suggest three changes.` |
| Browser game | `Use the web3d-developer agent: load hero.glb in three.js with meshopt and KTX2 support and cross-fade Walk to Run in 0.2 s.` |
| Shaders | `My material is pink in the exported build but fine in the editor. Find out why.` |
| HUD and sound | `Design the HUD for a shooter that works with gamepad and touch, and set up audio buses with volume sliders.` |
| Asset size | `Use the asset-pipeline-optimizer agent: assets/models is 180 MB. Get the web build under 40 MB without visible loss and add a budget check to CI.` |
| Own loader | `Use the gltf-loader-engineer agent: my C++ loader shows skinned meshes exploded. Check my joint matrices against the reference math.` |
| Proof | `/playtest jumping and landing` |
| Review | `/review-game` or `/check-assets assets/models` |

### As a team
Ask for several agents in one prompt. Say which work is independent (it can run in parallel)
and which depends on an earlier result.

**Feature from plan to proof**
```
Add online co-op for 4 players to this Godot project. Work as a team:
1. game3d-architect: choose the authority model and write the plan with risks.
2. godot-3d-developer: implement it from the kit's network scripts.
3. game-playtester: test with a server and two clients through the lag proxy.
Stop after step 1 and show me the plan before any code changes.
```

**New character, in parallel**
```
We are adding a new enemy from models/raider.glb. In parallel:
- asset-pipeline-optimizer: check it against our budgets and make a web version.
- fps-character-animator: list the clips we need and design the locomotion and hit reactions.
- godot-3d-developer: import it and wire up navigation and the animation tree.
Then game-playtester runs the level and reports with screenshots.
```

**New map**
```
Design a 5v5 map for our shooter. game3d-architect proposes a three-lane layout as a grid and
runs the level analysis (timings, sightlines, chokes, spawns). godot-3d-developer builds the
blockout from modular pieces. game-playtester runs it and reports where players can get stuck.
```

**Release check, in parallel**
```
We want to ship on Friday. In parallel and read-only:
- gltf-qa-reviewer: review all changes since the last tag.
- asset-pipeline-optimizer: run the budget check on every model.
- game-playtester: smoke-test desktop and phone viewport sizes.
Then give me one go / no-go list, ordered by severity, with evidence for each item.
```

**Take over an existing game**
```
game-repo-analyst: learn this repository and write the profile. Then game3d-architect: from
that profile, list the five biggest technical risks and what to fix first.
```

Tips: ask for evidence ("show the log", "with screenshots"); ask agents to stop and report
before costly or irreversible steps; keep read-only roles (reviewer, playtester) read-only.

## Model preview
```bash
python3 -m http.server -d skills/web3d-gltf/assets/preview 8000
```
Open http://localhost:8000, load a `.glb`, play its clips and test movement and cameras.

## Token cost
About 920 tokens are added to every session (names and one-line descriptions). Everything else
loads on demand: a skill's short guide when it triggers, reference files and code only when read.
Agents preload one or two skills and fetch others when needed. `tools/validate_kit.py` enforces the budget.

## Checks
`python3 tools/validate_kit.py` checks every skill, agent and command and runs all self-tests.
`python3 tools/test_godot.py --godot /path/to/godot` runs the GDScript files inside a real Godot.
GitHub Actions runs both on each push (Godot 4.8).

## Tested / not tested
Tested:
- Algorithms: self-tests in `skills/*/scripts/selftest.py`. glTF math compared with three.js, the
  meshopt decoder with meshoptimizer 1.3, the random generator with the PCG reference output.
- Godot: the gameplay scripts pass 29 checks in Godot 4.8 and 4.4, plus a network test between two
  Godot processes (prediction, reconciliation, input flood limit), also through 150 ms lag with loss. The glTF import rules, runtime
  loading, the extension example and the sample shader were run in 4.8. `godot_playtest.py` was
  run on a small test project, including broken scripts, scenes and shaders.
- Web: the three.js shader, audio and cross-fade examples ran in Chrome with three r188. The smoke
  test ran against the model viewer.
- The repo scan ran on Godot's demo projects; the asset check on Khronos sample models.

- Web, continued: the Babylon.js 9.40 and PlayCanvas 2.25 snippets and a WGSL shader covering the
  GLSL-to-WGSL table ran in Chrome. Bevy 0.20.1 glTF loading was compile-checked.
- Trial runs by fresh Claude agents following the kit's files (the plugin itself was not installed
  in those sessions): `/learn-game` on Godot's platformer demo, the playtester on a project with a
  planted bug (found), and the Godot developer building a two-player online game from the kit's
  scripts (worked under lag). Their findings are fixed in this version.
- Bot skill levels and the matchmaking window were simulated (`scripts/simulate.py`); results are in bots.md and multiplayer.md.

Not tested: whether Claude Code picks the right skill from its description in a live session,
Unreal and Unity specifics (engines.md is compiled from their documentation; nothing was run in
those engines), real phones, real GPUs and real networks. Budgets, genre values and tuning
numbers are starting points, not standards.

## Sources
Summaries of the Khronos glTF specification (CC-BY 4.0): https://github.com/KhronosGroup/glTF.
Also: https://github.com/godotengine/godot-docs, https://github.com/zeux/meshoptimizer.

## Ideas from
Workflow ideas (no text or code copied):
[Claude-Code-Game-Studios](https://github.com/donchitos/Claude-Code-Game-Studios),
[threejs-game-skills](https://github.com/majidmanzarpour/threejs-game-skills),
[awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills),
[godot-skills](https://github.com/EL4CTEO/godot-skills).

## Contributing
Issues and pull requests are welcome. Run `python3 tools/validate_kit.py` before sending one;
it checks every skill, agent and command, the token budget and all self-tests.

## License
[MIT](LICENSE) © 2026 Pierre Jochem. The referenced specifications and tools keep their own licenses.
