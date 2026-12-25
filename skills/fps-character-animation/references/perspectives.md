# Perspectives

| View | Rig | Notes |
|---|---|---|
| First person, viewmodel | separate arms + weapon | best weapon framing; own FOV; invisible to others |
| True first person (full body) | one body, camera at head | consistent shadows and legs; hide head from own camera; stabilize camera |
| Third person, other players | full body | readability and hitbox honesty matter most |
| Third person, own character | full body + over-shoulder camera | aim from camera ray, then aim the gun from the muzzle to that hit |
| Shadow / mirror / spectator / killcam | full body | the local player needs a world body even with a viewmodel |

## Viewmodel
- Render after the world with its own FOV (about 50-65 deg vertical) and a cleared or compressed
  depth range so it does not clip into walls. It then needs its own shadow handling.
- Tracers, flashes and casings spawned from the muzzle must be moved into world FOV space:
  `viewmodel_to_world_view`.
- ADS: blend so the sight's socket lands on the view axis: offset = inverse(sight_socket_in_viewmodel).

## True first person
Camera follows a smoothed head position, not head rotation. Keep rotation from input only; add
bob and recoil as small additive offsets with a user slider (motion sickness). Keep the camera inside
the collision capsule. Shoulders move with the camera so arms do not detach at steep pitch.

## Switching views
Keep one gameplay state and gait phase. On switch, do not restart clips: evaluate the new rig at the
current phase and inertialize the camera.

## Replication (other players)
Send state, not poses: position, velocity, body yaw, aim yaw/pitch, stance, weapon id, action id with
start tick. Clients derive blend weights. Interpolate about 100 ms in the past. Late events start at
the elapsed time, not at zero. Server-side hit detection must pose hitboxes with the same inputs
(or a documented simplified pose set); cosmetic layers (breathing, springs, ragdoll) never move
authoritative hitboxes noticeably.
