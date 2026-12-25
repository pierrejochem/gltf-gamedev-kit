# Genres: first decisions, main risks, usual values

Values are starting points seen across shipped games; tune by playtest. Units: metres, seconds.

| Genre | Decide first | Main technical risks | Prototype first |
|---|---|---|---|
| First-person shooter | single or multiplayer, movement speed, time-to-kill | netcode and hit registration, weapon feel, level streaming | one weapon, one enemy, one room |
| Third-person action | camera model, lock-on, melee or ranged | camera collision, animation blending and root motion, hit detection | move, camera, one attack with hit stop |
| Platformer (3D) | jump model, camera control | jump feel, camera in tight spaces, moving platforms | jump on greybox blocks |
| Racing / vehicles | arcade or simulation | vehicle physics stability, track streaming, ghost replays | one car on a flat plane and a ramp |
| Top-down / twin-stick | aim model, enemy counts | many agents (AI and rendering), readable effects | 100 enemies on screen at target frame rate |
| RTS / tactics | unit count, lockstep or server | pathfinding for groups, determinism, selection UI | 200 units moving through a choke point |
| RPG / open world | world size, save scope | streaming, quest and save state, content volume | walk across two streamed cells, save, reload |
| Puzzle / narrative | core mechanic, content pipeline | level editor or data format, undo, hints | one mechanic, three levels, undo |
| Survival / crafting | world persistence, co-op | large mutable world state, inventory UI, saves | place and remove objects, save, reload |
| Roguelike | run length, generator style | generator validity, balance over seeds | generator plus validator over 1000 seeds |
| Multiplayer party / co-op | host or dedicated, drop-in | join in progress, host migration | two clients moving with 150 ms simulated lag |
| VR | locomotion, comfort | constant 72-120 fps, motion sickness, hand interaction | stand, grab, throw at full frame rate |

## Usual values
| Quantity | Typical range |
|---|---|
| Walk / run / sprint (human scale) | 1.5-2 / 4-6 / 6-8 m/s; arena shooters up to 10 |
| Jump height / time to apex | 1.0-1.4 m / 0.3-0.45 s; fall gravity 1.3-2x |
| Coyote time, jump buffer | 0.08-0.15 s each |
| Eye height / capsule (1.8 m character) | 1.6-1.7 m / radius 0.3-0.4 m |
| Field of view | 90-105 horizontal at 16:9 on desktop, 65-80 on console TV |
| Hit stop | 0.03-0.1 s; longer for heavy hits |
| Input to visible response | under 100 ms total; under 50 ms feels sharp |
| Third-person camera distance | 2.5-4 m behind, pivot at shoulder height |
| Network tick / snapshot rate | 30-60 Hz simulation, 20-30 Hz snapshots (competitive: 60+) |
| Frame budget | 16.7 ms at 60 fps, 11.1 at 90, 8.3 at 120 |

## Which skills a genre leans on
- Shooters: fps-character-animation, game-architecture (netcode, camera-input, ai), shaders-vfx (muzzle, impacts).
- Platformers and action: game-architecture (physics, camera-input), game-dev-best-practices (feel).
- RTS, top-down: game-architecture (ai, maps navigation, netcode lockstep), gltf-asset-pipeline (instancing, LOD).
- Open world, survival: game-architecture (maps streaming, saves, procedural), gltf-asset-pipeline.
- Roguelikes: game-architecture (procedural, saves).
- Every genre: game-ui-audio, game-playtest before calling anything done.
