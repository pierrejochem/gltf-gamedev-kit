# Camera and input

Functions in backticks: `scripts/game_systems.py`.

## Input
- Game code reads actions ("jump", "fire"), never keys or buttons. Bindings are data and remappable.
- Sample input once per frame; consume it in the fixed simulation step. Buffer presses
  (`InputBuffer`, about 0.1 s) so slightly early presses count; allow late jumps (coyote time).
- Sticks: radial deadzone with rescale (`radial_deadzone`), not per-axis. Then a response curve
  (`response_curve`, exponent 1.5-2.5) for fine aim near the centre.
- Mouse look: add raw counts times sensitivity directly to the angles. No smoothing, no
  acceleration, no multiplication by delta time. Clamp pitch to about 89 degrees.
- Stick look: degrees per second times delta time; extra turn speed at full deflection after a short delay.
- Report sensitivity in a comparable unit (`cm_per_360`). Scale it when zoomed (`zoom_sensitivity`).
- Support several devices at once and switch prompts to the device used last.
- Touch: floating virtual stick where the thumb lands, large targets, look by dragging the
  right half; offer gyro aim where available.

## Field of view
Store vertical FOV internally; show players the horizontal value they expect
(`hfov_to_vfov`, `vfov_to_hfov`). Wide screens should see more to the sides (keep vertical FOV fixed),
not less at top and bottom. First-person weapons use their own FOV (skill fps-character-animation).
Offer a slider (about 70-110 horizontal at 16:9): a narrow view on a nearby screen makes many players motion sick.

## Smoothing that ignores frame rate
`x = lerp(x, target, 0.1)` per frame behaves differently at 30 and 144 fps. Use
`smooth_exp(x, target, rate, dt)` or a damped spring (`spring_damped`) for camera follow, UI
motion and aim recoil recovery. Smooth the camera position, never the player's aim input.

## Third person
- Pivot at the shoulders, boom behind (`camera_arm`): sphere-cast from pivot to the camera and
  pull in on hit, fast in, slow out. Ignore small props and the character itself.
- Over-shoulder aim: offset sideways, let the player swap shoulders. The crosshair ray comes
  from the camera; the bullet comes from the muzzle towards the crosshair's hit point, so
  check that the muzzle is not blocked.
- Fade or dither the character when the camera gets close.
- Look-ahead: shift the target slightly in the movement direction for platformers.
- Lock-on: frame both the player and the target; break the lock when sight is lost for a moment.

## First person
Camera at eye height (about 1.6-1.7 m for a 1.8 m character), collision capsule separate.
Head bob, sway and landing dip are small and can be switched off. Never rotate the camera
without player input for long; brief recoil that recovers is fine.

## Shake and comfort
Trauma model: trauma 0..1 added by events, decays over time; shake = trauma squared times noise.
Rotation shake for first person, small translation for third. A slider that scales to zero.
Avoid forced camera motion in VR entirely.

## Aim assist (gamepad)
- Friction: lower sensitivity while the crosshair is over a target.
- Magnetism: small rotation that follows a target while the player is moving or strafing.
- Bullet bending: hits count inside a small cone around the aim direction.
Scale all three with distance and never across walls. Off for mouse; disclose and equalize in
competitive play.
