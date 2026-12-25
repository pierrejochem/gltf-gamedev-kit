# Procedural generation

Functions in backticks: `scripts/game_systems.py`.

## Determinism first
- One seed defines the whole world. Use an algorithm you control (`Pcg32`): engine and language
  built-in generators differ between versions and platforms.
- One generator per purpose (layout, loot, decoration), each seeded from the world seed and a
  constant. Adding a decorative draw then never changes the layout.
- Stateless hashing for infinite worlds: `hash2(x, y, seed)` gives a cell its value in any order.
- Never use time, frame rate, floating-point accumulation over frames, or unordered containers
  as inputs. Store the seed and the generator version in saves.
- Float results can differ between CPUs and compilers: for multiplayer, generate from integers
  or send the result.

## Building blocks
| Technique | Good for | Function |
|---|---|---|
| Value / gradient noise, fBm | terrain height, biomes, clouds, density | `value_noise`, `fbm` |
| Cellular automaton | organic caves | `caves` |
| Binary space partition | room-and-corridor dungeons, building interiors | `bsp_rooms` |
| Poisson disk sampling | trees, props, spawn points with even spacing | `poisson_disk` |
| Wave function collapse | tile layouts that follow adjacency rules from an example | `adjacency_from_sample`, `wave_function_collapse` |
| Grammars, graph rewriting | mission structure: lock-and-key, pacing | - |
| Hand-made chunks, assembled | most shipped roguelikes: authored rooms, random arrangement | - |

Noise tips: domain-warp (offset the input by another noise) for natural shapes; ridged noise
`1 - abs(2n - 1)` for mountains; combine continent (low frequency) and detail (high frequency)
separately; simplex or gradient noise shows fewer grid artefacts than value noise.

## Always validate
A generator is not finished until it rejects bad output:
- Reachability: flood fill from the start (`flood`) must reach the exit and every required item.
- Fairness: distance from spawn to first enemy, resources before they are needed, no dead ends
  without reward.
- Metrics: door widths, jump distances and slopes within what movement allows (see maps.md).
- On failure: repair (carve a corridor) or reject and try the next seed. Count rejections in tests.

Test over thousands of seeds in CI and keep failing seeds as regression cases.

## Design
- Random arrangement of authored pieces beats fully random content: players notice repeated
  structure but enjoy recognisable, well-made parts.
- Control pacing with a critical path first (start to goal), then side branches.
- Keep generation fast or incremental; show progress; generate neighbours of open worlds on a
  worker thread and only commit finished chunks on the main thread.

## 3D output
Generated grids become geometry by placing modular glTF pieces on a fixed module size (for
example 4 m), instanced (EXT_mesh_gpu_instancing or engine instancing), with collision and
navigation built from the same grid.
