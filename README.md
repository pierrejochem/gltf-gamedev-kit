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
| game-playtester | runs the game and collects evidence |

## Skills
| Skill | Covers |
|---|---|
| game-director | entry point: detects the project, routes, defines done |
| game-playtest | proof that it works: browser smoke test, Godot checks |
| shaders-vfx | shader debugging, effects |
| game-ui-audio | HUD, menus, sound |
| gltf-format | GLB/glTF structure, extensions, inspection tool, meshopt decoder |
| gltf-runtime | math, animation, skinning, culling, shading, loader |
| game-dev-best-practices | code, game feel, accessibility, performance, testing, release |
| game-architecture | maps, physics, netcode, AI, rendering, production |
| fps-character-animation | shooter animation and reference algorithms |
| learn-game-repo | `/learn-game` writes `.claude/game-profile.md` |
| godot-gltf | import, suffixes, runtime API |
| web3d-gltf | web engines and the model preview page |
| gltf-asset-pipeline | compression, budgets, CI checks |

## Model preview
```bash
python3 -m http.server -d skills/web3d-gltf/assets/preview 8000
```
Open http://localhost:8000, load a `.glb`, play its clips and test movement and cameras.

## Checks
`python3 tools/validate_kit.py` checks every skill, agent and command and runs the self-tests;
GitHub Actions runs it on each push.

## Tested / not tested
Algorithms have self-tests (`skills/*/scripts/selftest.py`); the math was compared with three.js and the
meshopt decoder with meshoptimizer 1.3. The repo scan ran on Godot's demo projects.
The smoke test and asset check ran on the model viewer and Khronos sample models; the Godot commands
in game-playtest were checked against the docs, not run.
Engine code snippets, the agents' behaviour and a full `/learn-game` run are untested.
Budgets and tuning values are starting points.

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
