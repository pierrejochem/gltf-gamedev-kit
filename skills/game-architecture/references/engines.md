# Game engines (state: December 2026 - check current release notes before relying on a feature)

How this was checked: Godot statements were run in 4.8; the Bevy glTF line was compile-checked;
the web engines were run in Chrome. Unreal and Unity statements come from their release notes
and documentation only: nothing was run in those engines.

## Current releases
| Engine | Version | Language | Model | Notes |
|---|---|---|---|---|
| Godot | 4.8 (Dec 2026) | GDScript, C# (.NET 10), C++ via GDExtension | scene tree of nodes | MIT licence, small, fast iteration; 4.8 adds texture streaming and Trail3D |
| Unreal Engine | 5.9 (Dec 2026); 5.8 was the last planned major UE5 release, UE6 in development | C++, Blueprints, Verse (UEFN) | actors and components | highest-end rendering and tools; source available; web export experimental in 5.9 |
| Unity | 6.7 LTS (Dec 2026); Unity 7 in preview (CoreCLR) | C# | GameObjects and components, or ECS (DOTS) | widest platform reach, strongest on mobile; Built-in Render Pipeline deprecated since 6.5: use URP or HDRP |
| Bevy | 0.20 (Oct 2026) | Rust | ECS throughout | code-first, no full editor yet, API changes every release; glTF built in (`bevy_gltf`, compile-checked with 0.20.1) |
| three.js / Babylon.js / PlayCanvas | r188 / 9.x / 2.x | JavaScript, TypeScript | scene graph (PlayCanvas: entities and components, optional cloud editor) | browser-native; see skill web3d-gltf |
| Others | O3DE, Stride, Defold, Flax, custom | | | choose for a specific need or team skill |

Licence terms, fees and platform support change: read the current terms before committing.

## How they differ
| Topic | Godot | Unreal | Unity |
|---|---|---|---|
| Rendering | Forward+, Mobile, Compatibility (OpenGL); SDFGI / VoxelGI / lightmaps | Nanite virtualized geometry, Lumen dynamic GI, MegaLights (many shadowed lights), virtual shadow maps, Substrate materials | URP (scalable), HDRP (high end), GPU Resident Drawer, Adaptive Probe Volumes |
| Large worlds | manual streaming, large-world-coordinates build option | World Partition, HLOD, level instances, PCG framework | Addressables, scene streaming, ECS subscenes |
| Physics | Jolt (built in) or Godot Physics | Chaos | PhysX (GameObjects), Unity Physics / Havok (ECS) |
| Animation | AnimationTree, IK modifiers, retargeting | Animation Blueprints, Control Rig, motion matching, Mover | Animator (Mecanim), Animation Rigging, Timeline |
| AI | NavigationServer (navmesh, avoidance); behaviour via add-ons | behaviour trees, State Tree, EQS, Mass (crowds), Smart Objects, Learning Agents | NavMesh (AI Navigation), Behavior package, ML-Agents |
| Networking | RPCs, MultiplayerSpawner / Synchronizer; no built-in prediction | actor replication; Iris is the newer, opt-in system (not the default, and it does not work with Replication Graph), Mover with network prediction, dedicated servers, EOS | Unity Netcode: Netcode for GameObjects and for Entities, being unified, with client prediction for GameObjects (GhostObjects) from 6.7 |
| UI | Control nodes | UMG, Slate, Common UI | UI Toolkit, uGUI |
| VFX and shaders | GPUParticles, visual shaders, shading language | Niagara, material editor | VFX Graph, Shader Graph |
| glTF | native import and export, runtime loading | import through Interchange (assets or whole scenes into a level), glTF exporter | glTFast package: editor and runtime import; export is marked experimental |
| Web target | yes (WebAssembly; threads optional) | experimental (5.9, WebGPU) | yes (WebGL; WebGPU where supported) |

Shared direction across engines: GPU-driven rendering, dynamic global illumination, temporal
upscaling (FSR, DLSS, XeSS, TSR), hardware ray tracing as an option, WebGPU on the web,
procedural world tools, ECS or data-oriented paths for large entity counts, and editor
integration for AI assistants (MCP servers in Unreal 5.8+, community ones elsewhere).

## Architecture models
- Node / scene tree (Godot): everything is a node; scenes nest. Simple and flexible; for tens
  of thousands of objects use servers (RenderingServer, PhysicsServer) or MultiMesh directly.
- Actor-component (Unreal, Unity GameObjects): objects own components with behaviour.
  Familiar; cache-unfriendly at very large counts.
- ECS (Bevy, Unity DOTS, Unreal Mass): data in tables, logic in systems over queries.
  Scales to very many entities and to multithreading; more upfront structure.
Whatever the engine: keep simulation separate from presentation (see systems.md), and keep
the game's rules testable without rendering.

## Choosing
| If the project is | Lean towards |
|---|---|
| Small team, 2D or stylized 3D, fast iteration, open source | Godot |
| High-end 3D, large worlds, shooter with dedicated servers, film-quality characters | Unreal |
| Mobile first, many platforms, large asset-store and hiring pool, XR | Unity |
| Runs in a browser tab, instant load, embeds in a site | three.js, Babylon.js, PlayCanvas (or Godot / Unity web export for bigger games) |
| Simulation-heavy, Rust team, engine as a library | Bevy |
| Unusual requirements (deterministic lockstep at scale, custom renderer) | custom or a framework, only with engine experience on the team |

Decide with a one-week prototype of the riskiest feature in the top two candidates. Also weigh:
team experience (usually decisive), target hardware, console support (Godot needs a third-party
porting partner), build sizes, iteration time, source access, long-term licence cost.

## Moving between engines
Portable: glTF assets, textures, audio, design data in plain files, algorithms kept engine-free
(the reference code in this kit). Not portable: scenes, materials and shaders, animation graphs,
UI, editor tooling. Units and axes differ: Godot and glTF are metres, Y up, right-handed;
Unity is metres, Y up, left-handed; Unreal is centimetres, Z up, left-handed. Importers convert,
custom data and code do not.
