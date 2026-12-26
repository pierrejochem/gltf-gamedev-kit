# Locomotion

## Blend and sync
- 1D by speed: idle, walk, run. 2D by velocity in character space when the body can face away
  from the movement (strafe, back).
- Walk and run share one phase: 0 = left foot plants. Never blend two gaits that run on their own
  clocks; legs cross and the stride shrinks.
- Cycles per second = speed / blended stride length. Below walking speed, slow the steps and blend
  with idle instead of playing a very slow walk.
- A clip can be stretched about 0.8x to 1.2x. Outside that, author another gait.

## Feet
| Symptom | Cause | Fix |
|---|---|---|
| Slide forward or back at constant speed | clip speed differs from movement | match rate to speed (motion.py) |
| Slide only while blending | gaits out of phase | sync phases at foot plants |
| Slide at start and stop | instant velocity | accelerate 8-20 m/s2, or start/stop clips |
| Feet through slopes and stairs | no ground adaptation | two-bone leg IK, lower the pelvis first |
| Planted foot drifts on turns | body rotates around it | turn-in-place clips or foot lock |

## Root motion
Gameplay-driven is predictable, networked and responsive. Root motion for vaults, mantles,
takedowns and emotes: apply the root's delta to the character body, remove it from the pose, and
let collision stop it. One clip set must be all in place or all root motion.

## Turning and direction
- Rotate towards the movement with a damped approach; 8-15 rad/s reads well.
- Standing: turn in place once the camera differs by more than about 60 degrees.
- Sharp reversals at run speed: pivot clip, or slow down, turn, speed up.

## Jumps
Anticipation (very short or none for player input), rise, fall, land. Drive rise and fall from
vertical velocity, not clip time, so any height works. Landing strength from fall speed; blend it
additively when the player keeps moving.

## States and transitions
Grounded, air, landing, action. Cross-fade 0.1-0.2 s; inertialization or a damped spring gives
smoother results without evaluating both poses. Keep coyote time and input buffering in gameplay,
not in animation.

## Review
Walk, run, start, stop, turn, reverse, strafe, back, jump while moving, stairs, a slope, 30 fps,
and the same character seen by another player.
