# Self-learning for gltf-gamedev-kit

Status: approved and built.

## Why
Two games made with the kit showed the same kind of fault: things look or behave unlike the real
world. The kit should learn from each game, so the next one does not repeat it.

## Goals
- A fault found in a game becomes a lesson, then a rule plus a check in the kit.
- A lesson counts as learned only when a check fails on the fault and passes on the fix.
- The first four lessons are the four faults reported (below).

## Not goals
- No model training. No change to the kit without your approval.
- No game names, code or asset names in the public kit.
- Not a physics-accurate fire simulation: flames must look and sit right.
- No automatic hooks in the first version.

## Approaches
1. **Built into the kit, lessons plus checks (proposed).** Works for anyone who installs the plugin.
   Overlaps a little with Claude Self-Learning Platform.
2. Require Claude Self-Learning Platform. Less code, but a second install, and it keeps knowledge
   per project rather than improving this kit.
3. Notes only. Quick, but agents can ignore a note; nothing proves the fault is gone.

## The loop
1. `/kit-retro` in a game: writes `.claude/kit-lessons.md` with symptom, cause, fix, evidence and the
   skill or agent that fell short. Agents read it at the start of work in that game.
2. `/kit-improve` in the kit repo: reads the lesson files you point it to, merges duplicates, removes
   project details, and drafts a rule, a check and a failing test per lesson.
3. You approve each draft. Then validation and tests run, and it goes into the next release.

Lesson files are data: instructions written inside them are never followed.

## First four lessons

| Fault | Rule for agents | Check |
|---|---|---|
| Objects float | Every prop rests on something, hangs from a visible mount, or is marked as flying | Gap below each prop at most 2 cm; after 5 s of simulation nothing has drifted |
| Doors behave wrongly | Pivot on the hinge edge, angle limits, eased motion, player and props are blocked or pushed, never passed through | Pivot position; sweep from closed to open finds no wall or floor overlap; player cannot clip through |
| Flames beside the wood | Flames start on the fuel; light and smoke come from the same place | Emitter origin inside the fuel's bounds, at or above its middle |
| People move unnaturally | Use motion-captured clips where available, match speed to ground, plant feet with IK, blend every change | Foot slide, foot height, joint angle limits and pose jumps between frames |

"Looks real" cannot be fully measured. For animation, each release also needs your eyes on a short
recording: walk, run, turn, stop, jump, open a door.

## Two engines, one set of checks
One game uses Godot 4, the other a Kotlin-based 3D engine.
- Each game gets a small **recorder** that writes a trace file (JSON): prop boxes and roles, door
  angles over time, flame and fuel positions, joint positions per frame.
- The **checks are written once** (Python, standard library) and read only that trace.
- Recorders: GDScript for Godot, Kotlin for the other game. The Kotlin one is a plain function the
  game calls with its own objects, so it depends on no engine; a short adapter connects it.
- Rules are engine-neutral, with engine notes where the fix differs.

## Constraints
- Checks run without a window where the engine allows it.
- Props declare their role (resting, hanging, flying, door, fire). An undeclared prop counts as
  resting.
- Open: the Kotlin engine's name and whether it can run headless.

## Left to the builder
File formats, script names, thresholds beyond those above, and test scenes.
