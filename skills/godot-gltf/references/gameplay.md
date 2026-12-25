# Godot 4 gameplay scripts

Ready-to-copy files in `assets/gdscript/`. All of them pass `tools/test_godot.py` in the kit's
repository against Godot 4.8 and 4.4 (29 checks headless, plus a two-process network test, also through a lag proxy).

| File | Gives you | Use |
|---|---|---|
| fps_controller.gd | first-person movement: acceleration, sprint, jump from height and time-to-apex, coyote time, jump buffer, mouse and stick look | attach to a CharacterBody3D with a CollisionShape3D and `Head/Camera3D` |
| locomotion_tree.gd | AnimationTree blending idle, walk, run by speed with synced cycles | `LocomotionTree.build(anim_player, &"Idle", &"Walk", &"Run", 1.5, 4.5)` |
| hitscan.gd | instant-hit ray with collision mask and exclusions | `Hitscan.fire(camera, 100.0, mask, [player.get_rid()])` in `_physics_process` |
| save_game.gd | JSON saves: version, checksum, rename into place, backup | `SaveGame.save("user://slot1.sav", data)`, `SaveGame.load_save(path)` |
| scene_loader.gd | threaded scene loading with progress signals | add as a node, `start(path)`, connect `finished` |
| net_session.gd | host or join an ENet session, peer signals | add one node; `host(port)` or `join(address, port)` |
| net_player.gd | server-authoritative movement with client prediction, reconciliation, input validation and a one-input-per-tick limit | same node path on server and clients; owning client calls `local_input(move)` each physics tick |
| remote_interpolator.gd | smooth display of other players from received positions | `push(now, position)` on `NetPlayer.snapshot`, `sample(now)` each frame |
| bot_navigator.gd | NavigationAgent3D that returns a movement direction and signals when stuck | child of the bot body; `go_to(point)`, `next_direction(delta)` |
| game_audio.gd | volume sliders in decibels, varied one-shot sounds | `GameAudio.set_bus_volume(&"Music", 0.7)` |

## Facts the tests confirmed
- Forward is -Z. `Input.get_vector("move_left", "move_right", "move_forward", "move_back")`
  gives y = -1 for forward, so `basis * Vector3(x, 0, y)` moves the right way.
- Jump from design values: `gravity = 2h / t^2`, `velocity = gravity * t` (h = height, t = time to apex).
  Measured apex 1.15 m for h = 1.1 at 60 physics ticks: discrete steps overshoot slightly.
- `look_at(target, Vector3.UP, true)` turns a model whose front is +Z (glTF convention) towards the target.
- `Input.action_press()` drives `Input.is_action_pressed` and `is_action_just_pressed`, which is
  why the controller polls instead of using `_unhandled_input` for jumping: it stays testable.
- `AnimationNodeBlendSpace1D.add_blend_point` warns in 4.8 when no name is passed; the name
  parameter does not exist before 4.8, so the script leaves it out. Harmless.
- JSON turns integers into floats: convert after loading (`int(data.hp)`).
- `DirAccess.rename_absolute` works on `user://` paths and replaces the save in one step.
- Mouse look only while `Input.mouse_mode == Input.MOUSE_MODE_CAPTURED`; set it on click and
  release it on `ui_cancel`. In web exports capture needs a user gesture.

## Multiplayer facts the network test confirmed
- Two headless Godot processes over ENet on localhost: 120 predicted inputs end at exactly the
  server's position after reconciliation; a client flooding 300 inputs in one second gets 89 accepted.
- `multiplayer.is_server()` logs an error while a client is still connecting: check the peer's
  connection status first (see `net_player.gd`).
- RPC arguments arrive as plain Variants: validate type and size of everything (`_submit`).
- A SceneTree script has no `multiplayer` property; use `root.multiplayer`.
- Through `lag_proxy.py` (skill game-playtest; 150 ms round trip, 20 ms jitter, 3% loss each way) the
  same test passes: prediction stays exact, about 12 inputs are in flight at any time. The owning
  client must call `local_input` every tick, also when idle, or a lost final acknowledgement is never replaced.
- `net_player.gd` snaps other players to the latest state. For smooth remote players buffer
  snapshots and interpolate (skill game-architecture, netcode.md).

## Building a multiplayer game from these scripts
- Layout: dedicated server (`--headless`, calls `host`), every player is a client. As shipped the
  server cannot also be a player.
- Spawning is yours to write: name each NetPlayer node by its peer id under one parent; on
  `peer_joined` the server creates the node, tells the newcomer about existing players and
  everyone about the newcomer with reliable RPCs; on `peer_left` remove it. Or use MultiplayerSpawner.
- Own player: predicted position, shown at once. Other players: `RemoteInterpolator`.
- Handle `NetSession.server_lost`. Call `--import` once after copying scripts with `class_name`.
- Commit the `.uid` files Godot creates next to scripts; never `.godot/`.
- Test with a server and two clients as separate processes, through `lag_proxy.py`
  (skill game-playtest, references/godot.md). Also load skill game-architecture (netcode.md).

## Patterns
- Character scene: CharacterBody3D > CollisionShape3D (capsule), Head > Camera3D, and the imported
  glTF model as a child. Keep the model on its own visual layer in first person so the camera
  can hide the body or show only arms.
- Animation events: add a Call Method track for footsteps and reload sounds.
- Pools: keep bullets, decals and one-shot particles as hidden nodes; reuse instead of `queue_free`.
  `GPUParticles3D.restart()` replays a one-shot burst.
- Physics layers: name them in Project Settings (world, player, enemy, projectile, trigger) and
  set masks explicitly; the default "everything collides" hides bugs.
- Signals up, calls down: children emit signals, parents call methods on children.
- `@export` tuning values and Resources for data (weapons, enemies) so designers edit without code.
- Autoloads only for true globals (settings, save, audio, scene switching).
