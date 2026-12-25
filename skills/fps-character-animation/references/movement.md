# Movement

## Layer stack (evaluate in this order)
1 locomotion (full body) -> 2 stance -> 3 upper-body weapon pose (bone mask from spine, blended in
model space so hips do not tilt the gun) -> 4 actions (fire, reload, throw) -> 5 aim offset ->
6 additives (breathing, recoil, flinch, lean) -> 7 IK (feet, off hand) -> 8 springs (straps, gear).

Additive clip: delta = inverse(ref) * pose (rotation), pose - ref (translation);
apply base * slerp(identity, delta, weight).

## Locomotion
- 2D blend space on velocity in character space: idle, walk/run in 4 or 8 directions
  (`blend_weights_2d`). Sync all on one gait phase (`advance_phase`), left foot down at 0, right at 0.5.
- Match speed with `play_rate`; beyond about +-25% author another clip.
- Starts, stops, pivots: dedicated clips chosen by predicted motion, or motion matching.
- Strafing backwards: flip to the backward set with hysteresis (e.g. enter 100 deg, leave 80 deg).
- Turn in place: `turn_in_place`, plus a step clip while turning.

## Transitions
Prefer inertialization (`Inertializer`): switch instantly to the new clip and decay the old
difference. Half-life: 0.03-0.06 s for fire and hit, 0.08-0.15 s for locomotion. For rotations apply
it to the rotation vector of src * inverse(dst). (Popularized by D. Bollo, GDC 2018.)

## Aim
Pitch shares over spine, chest, neck (e.g. 2:3:1) via `distribute_angle`, or a 3x3 aim-offset
pose grid. Gun direction is finally corrected so the muzzle points at the aim target; when the
target is closer than the muzzle, lower or retract the weapon instead.

## IK
- `two_bone_ik` for legs and arms; convert positions to rotations with `quat_from_to`
  (rotate root, then recompute child, then rotate mid). Keep the pole from the animated pose.
- Feet: raycast under each foot, move pelvis down by the lowest offset, then solve legs, align foot
  to ground normal with a limit. Lock planted feet (`FootLock`) using contact curves.
- Off hand: target a socket on the weapon after all weapon motion; fade IK out during reloads.
- Fade every IK weight with a spring; never toggle.

## Weapons
- Fire: instant kick, additive, spring recovery. Separate camera recoil (gameplay) from
  model kick (cosmetic).
- Sway: `spring` toward `sway(look_rate)`; bob: `bob(distance, stride)` so it matches steps.
- Reload events (mag out, mag in, chambered) are timeline markers; gameplay ammo changes on the
  marker, and an interrupted reload resumes from the last one.

## Human-like detail
| Behaviour | How |
|---|---|
| Breathing | 0.2-0.3 Hz idle, faster after sprint, additive on chest and weapon |
| Weight shift | idle variations every 4-12 s, random, never identical twice in a row |
| Lean into motion | tilt from acceleration, spring smoothed, a few degrees |
| Look before turn | eyes, then head, then torso, 50-150 ms apart |
| Anticipation | short counter-move before jumps and throws (skip it on firing) |
| Landing | crouch depth from impact speed, pelvis spring |
| Flinch | additive, direction from hit, weighted by damage |
| Death | hit clip, then blend to powered or plain ragdoll with initial bone velocities |
| Variety | per-character rate 0.95-1.05 and pose offsets so squads are not in unison |

These values are starting points; tune by eye.

## Motion matching (when clip graphs grow too large)
Database of mocap frames; feature = future trajectory points and directions, foot positions and
velocities, hip velocity; normalize per feature; every ~0.1 s pick the lowest weighted squared
distance, then inertialize. (S. Clavet, GDC 2016.) Needs much data and tooling.
