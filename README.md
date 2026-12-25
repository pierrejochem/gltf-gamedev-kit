<p align="center"><img src="assets/banner.svg" alt="glTF Game Dev Kit" width="100%"></p>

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
Use one of the two ways, not both. The repository is private, so Git needs to be signed in to GitHub.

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

## License
[MIT](LICENSE) © 2026 Pierre Jochem. The referenced specifications and tools keep their own licenses.
