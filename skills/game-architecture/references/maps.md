# Maps and levels

## Design
- Metrics first, in metres: player 1.8 tall, 0.35-0.4 radius; door 1.2 x 2.4; low cover 1.0,
  high cover 1.8+; step 0.3 max; walkable slope about 45 deg. Starting values: tune to movement.
- Shooters: three-lane or interlocking loops, timed first contact, sightline lengths matched to
  weapon classes, no spawn visible from enemy positions, landmarks for orientation.
- Greybox with final metrics, playtest, then art. Track deaths, positions and time-to-contact heatmaps.

## Technical structure
Keep separate layers: visuals, collision, navigation, gameplay markers (spawns, objectives,
triggers), lighting, audio zones. Gameplay must run with visuals removed (server, tests).

| Map type | Structure | Streaming |
|---|---|---|
| Arena | single scene | load all |
| Linear | chapters/rooms | preload next, unload previous |
| Open world | grid cells + hierarchical LOD | load ring around player with hysteresis; async IO |
| Modular / interior | tile or module kit, portals | by room graph |
| Procedural | seed + rules (grammar, WFC, noise) | deterministic from seed; validate reachability |

Large worlds: f32 loses precision far from origin (about 1 mm at 10 km); use origin shifting or
double-precision world positions with camera-relative rendering. Open worlds: open-world.md.

## Visibility and detail
Frustum culling, occlusion culling, LOD with hysteresis, instancing for props, impostors far away.

## Navigation
- Navmesh (Recast-style: voxelize, walkable spans, regions, contours, polygons) for 3D levels;
  grid + `astar` for tile games; flow fields for large crowds to one goal.
- Path = A* over polygons, then string pulling (funnel). Add links for jumps, ladders, doors.
- Local avoidance (RVO/ORCA) on top. Rebuild only dirty tiles.

## glTF as map exchange
Name-based markers or `extras` for spawns and triggers, shared meshes reused by node
(EXT_mesh_gpu_instancing), separate simplified collision meshes (Godot: -col / -colonly).
