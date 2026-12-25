# Open world (free roam)

Tested streaming code for Godot: skill godot-gltf, assets/gdscript/world_streamer.gd.

## Decide first
- Size from travel time: walk 1.5-5 m/s, car about 30 m/s. Content must fill it (something new
  every 30-60 s of travel), so build one square kilometre well before adding more.
- Handmade, generated, or generated base plus handmade points of interest (procedural.md).
- Multiplayer changes everything below; decide before building cells.

## Grid and streaming
- Cell 64-256 m. Load ring = view distance for gameplay; unload ring at least one cell larger.
- Fastest vehicle must not outrun loading: speed x worst load time < distance to the ring edge.
- Load off the main thread, instance a little per frame, nearest first. Loading screen until the
  cells around the player are in.
- Detail by distance: full cells near; merged low-poly (HLOD) farther; impostors or a skyline
  mesh at the horizon. These stay loaded and hide the streaming edge.
- Keep the player, quests, time of day, weather and UI outside the cells.
- Budget per cell (triangles, draw calls, textures, bodies) and check it in CI.

## State
- Cells are content; changes are state. Store only what differs, keyed by cell and a stable
  object id, with JSON-safe values; put it into the save (saves.md).
- Save positions as cell plus offset, so origin shifting cannot corrupt them.
- Far things that must go on (traffic, NPC schedules, crops) run as data without nodes, updated
  rarely, or are computed from elapsed time when the cell returns.

## Precision
32-bit floats give about 1 mm steps at 10 km: jitter in cameras, physics and animation.
- Single player: shift the origin by whole cells (WorldStreamer.shift_distance). Move everything
  that stores a world position: bodies outside cells, particles in world space, nav targets, AI memory.
- Alternative: an engine build with double precision (Godot `precision=double`).
- Multiplayer: do not shift on a server holding players in different places. Send cell + offset
  or use double precision.

## Navigation and AI
- One navigation region per cell, baked offline, with matching edges so neighbours connect.
- Long routes: path on a coarse graph of cells and roads, then navmesh locally.
- Spawn and despawn AI by distance with hysteresis, outside the camera view.

## Web (three.js, not tested)
Same grid: a Map from "x,z" to a promise of `GLTFLoader.loadAsync`, a few requests at a time.
On unload remove the scene and dispose geometries, materials and textures that no other cell
uses, or memory keeps growing. Serve Draco or meshopt plus KTX2; set cache headers.

## Verify
Cross a cell border back and forth; drive at top speed in a straight line; teleport; save, quit
and load far from the origin; watch frame-time spikes and memory over a long walk.
