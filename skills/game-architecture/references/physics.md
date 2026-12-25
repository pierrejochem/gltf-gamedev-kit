# Physics and collision

## Simulation
- Fixed step (`FixedStep`), render interpolated. 60 Hz default; higher for fast or stiff systems.
- Semi-implicit Euler (`integrate`). Do not use variable dt in gameplay physics.
- Use a proven engine for rigid bodies (Jolt, PhysX, Rapier, Box2D for 2D); write only game-specific
  movement and queries yourself.

## Pipeline
broad phase (sweep and prune, BVH, `SpatialHash`) -> narrow phase (analytic pairs, SAT, GJK/EPA)
-> contact manifold -> solver (sequential impulses) -> integrate -> sleep.

## Shapes
Sphere, capsule, box before convex hull before triangle mesh. Triangle meshes only static.
Use layers and masks. Mass ratios beyond about 10:1 in stacks or joints are unstable.

## Character movement (kinematic, not a rigid body)
Sweep the capsule, slide along normals (`move_and_slide`), plus step-up, slope limit, ground snap,
moving platforms. Jump by design: `jump_parameters`. Feel: coyote time about 0.1 s, jump buffer
about 0.1 s, higher gravity when falling, air control limit.

## Fast objects
Bullets: hitscan ray, or sweep the segment travelled each step. Enable continuous collision
detection for fast rigid bodies.

## Determinism
Needed for lockstep and rollback. Floating point differs across compilers and CPUs: use an engine
that documents cross-platform determinism or fixed point; fix iteration order; seed the RNG.

## Destruction, vehicles, cloth, ragdolls
Pre-fractured pieces with a debris budget; raycast wheels with spring-damper for vehicles; cloth
and hair cosmetic only; ragdoll from animated pose with initial velocities and joint limits.
