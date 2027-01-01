# Level design

maps.md covers the technical structure (layers, streaming, navigation). This file covers
designing the space. Code in backticks: `scripts/level_tools.py` (works on a top-down grid of a blockout).

## Process
1. Goals: what the level teaches or tests, mood, length, the one memorable moment.
   For combat games, design the fights, weapons and enemies before the layout.
2. Paper: bubble diagram of spaces and connections, then a top-down sketch with metrics.
3. Blockout (greybox): untextured geometry at final scale, playable within days. Use the real
   character controller, camera and weapons. No art until it plays well.
4. Playtest, watch, change, repeat. Record positions and deaths (`Heatmap`).
5. Script events, doors, triggers and AI on the blockout and playtest them.
6. On a locked layout: lighting, set dressing and art passes, audio, effects, optimization, final
   collision. Process order adapted from The Level Design Book, https://book.leveldesignbook.com/
Late layout changes cost ten times more after art: lock in stages and say so.

## Metrics
Fix them with the character controller before building anything, publish them as a sheet and a
"gym" level: character size, walk/run speed, jump height and distance, step and slope limits,
door and corridor sizes, cover heights (see maps.md for starting values), camera clearance for
third person, vehicle turning radius. Build on a grid that matches the modular kit (for
example 4 m with 0.5 m sub-steps).

## Guiding the player without a marker
- Landmarks: one tall, unique silhouette per area, visible from far away, for orientation.
- Leading lines and framing: paths, pipes, railings and doorways that point to the goal.
- Light and contrast: the way forward is the brightest or most saturated thing in view;
  motion (a flag, sparks, an animal) pulls the eye.
- Affordance language: one consistent look for climbable, breakable, interactive (a colour,
  a material) and never the same look on things that are not.
- Breadcrumbs: pickups, enemies and props along the intended route.
- Gates and valves: a drop or a closing door prevents backtracking and controls what is loaded.
- Show the goal early, then make the player find the way (vista, then descent).
- Open worlds: points of interest visible from each other, something new every 30-60 s of
  travel, terrain that hides and reveals (hills, not flat plains), roads that suggest but do not force.

## Pacing
Alternate intensity: combat, calm, exploration, puzzle, story, set piece. Draw the beat chart
(intensity over time) before building; avoid long flat stretches and back-to-back peaks.
Teach a mechanic safely, test it, then combine it with others, then twist it.
Reward exploration off the main route; make the main route obvious.

## Combat spaces
- Give the player choices: at least two routes, a flank, high and low ground, places to retreat.
- Cover: spaced so that moving between pieces is a short risk (3-6 m sprint); low cover to
  shoot over, high cover to break lines of sight. `cover_ratio` measures how much floor is near cover.
- Enemy entrances visible to the player; avoid spawning enemies behind them.
- Sightlines sized to the weapons in play (`longest_sightline`, `exposure_map`): long lines
  favour precision weapons, tight corners favour shotguns.
- Arena shape: fronts (where each side holds), no-man's-land between them, flank routes that
  take longer than the direct one.
- Readability: floor, cover and hazards distinguishable at a glance; enemies contrast with the background.

## Multiplayer maps
- Structure: lanes (commonly three) with connectors, or loops and overlapping circuits for
  arena shooters. No dead ends in fast modes.
- Timing: measure routes, not distances. First contact after about 8-15 s (`time_to_contact`);
  both teams reach each objective within about a second of each other (`objective_balance`).
- Chokepoints (`chokepoints`) create fights; every choke needs a slower way around
  (`alternative_routes`), or matches stall.
- Spawns: not visible from enemy positions, a minimum distance away, several exits
  (`pick_spawn`). Prevent spawn trapping with protected exits or dynamic spawn selection.
- Fairness: mirror or rotate the layout for symmetric modes; asymmetric maps need side swaps
  and balanced timings. Verticality adds depth but high ground must have a counter-route.
- Callouts: every area nameable ("red house", "bridge"); distinct colour and landmark per area.
- Large-scale modes (battle royale, extraction): points of interest with loot tiers, terrain and
  cover between them, traversal options, a shrinking play area or extraction points that force movement.
- Check performance where sightlines are longest and where all players can meet.

## Building efficiently
- Modular kits on a grid: walls, floors, corners, doors, trims with consistent pivots. A small
  kit used well beats many unique meshes; break repetition with props, decals and lighting.
- Procedural assistance (scattering, splines for roads and fences, rule-based set dressing) for
  volume; hand-author the layout and the hero spaces. See procedural.md and engines.md.
- Keep collision, navigation and gameplay markers separate from visuals (maps.md) so that the
  art can change without breaking play.

## Validate with data
Rasterize the blockout top-down (walkable = floor, anything blocking movement or sight = wall)
and run `level_tools.py`: sightlines, exposure, route times, chokes, spawn safety. Then run bot
matches (bots.md) and human playtests and compare heatmaps: where people die, where they never
go (`Heatmap.unused`), how long rounds last, which side wins. Change one thing per iteration.

## Accessibility and comfort
Do not rely on colour alone for the route or for hazards. Avoid narrow precision jumps as the
only way forward. Keep ceilings and corridors comfortable for the camera. Checkpoints before
hard sections; no long unskippable walks after failure.
