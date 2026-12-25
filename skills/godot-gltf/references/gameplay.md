# Godot 4 gameplay scripts

Ready-to-copy files in `assets/gdscript/`. All of them pass `tools/test_godot.py` in the kit's
repository against Godot 4.8 and 4.4 (41 checks headless, plus a multi-process network test, also through a lag proxy).

| File | Gives you | Use |
|---|---|---|
| fps_controller.gd | first-person movement: acceleration, sprint, jump from height and time-to-apex, coyote time, jump buffer, mouse and stick look | attach to a CharacterBody3D with a CollisionShape3D and `Head/Camera3D` |
| locomotion_tree.gd | AnimationTree blending idle, walk, run by speed with synced cycles | `LocomotionTree.build(anim_player, &"Idle", &"Walk", &"Run", 1.5, 4.5)` |
| hitscan.gd | instant-hit ray with collision mask and exclusions | `Hitscan.fire(camera, 100.0, mask, [player.get_rid()])` in `_physics_process` |
| save_game.gd | JSON saves: version, checksum, rename into place, backup | `SaveGame.save("user://slot1.sav", data)`, `SaveGame.load_save(path)` |
| scene_loader.gd | threaded scene loading with progress signals | add as a node, `start(path)`, connect `finished` |
| net_session.gd | host or join an ENet session, peer signals | add one node; `host(port)` or `join(address, port)` |
| net_player.gd | server-authoritative movement: client prediction and reconciliation, server input buffer (one input per tick), fixed-rate snapshots, input validation; the host can own a player | owning peer calls `local_input(move)` every physics tick |
| net_spawner.gd | one NetPlayer per connected peer on every side, late joiners included | same node path everywhere; server calls `start_server(include_host)` |
| net_player_view.gd | the visible part of a player: follows your own, interpolates others | add under a NetPlayer, put the model under it |
| remote_interpolator.gd | interpolation used by the view: adaptive delay, glide after gaps | on its own: `push(now, position)`, `sample(now)` each frame |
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

## Building a multiplayer game from these scripts
```gdscript
# one scene for server and clients: a NetSession node "Net" and a NetSpawner node "Players"
func _ready() -> void:
	$Players.player_spawned.connect(_on_player_spawned)
	if "--server" in OS.get_cmdline_user_args():
		$Net.host(7777)
		$Players.start_server(false)      # true: the host also gets a player
	else:
		$Net.join("127.0.0.1", 7777)

func _physics_process(_delta: float) -> void:
	var peer := multiplayer.multiplayer_peer
	if peer == null or peer.get_connection_status() != MultiplayerPeer.CONNECTION_CONNECTED:
		return                            # still connecting
	var me: NetPlayer = $Players.player(multiplayer.get_unique_id())
	if me:                                # every tick, also when standing still
		me.local_input(Input.get_vector("move_left", "move_right", "move_forward", "move_back"))

func _on_player_spawned(player: NetPlayer) -> void:
	var view := NetPlayerView.new()       # smooths other players, follows your own at once
	view.add_child(preload("res://character.tscn").instantiate())
	player.add_child(view)
```
This example ran as a project in Godot 4.8: a headless server and two clients, no errors, each
client's player moving on the server.
- Your own player shows the predicted position at once; the server corrects it silently.
- Handle `NetSession.server_lost`. Run `--import` once after copying scripts with `class_name`.
- Commit the `.uid` files Godot creates next to scripts; never `.godot/`.
- `net_player.gd` moves on a plane with no collision: replace `simulate()` with your movement,
  keeping it a pure function of state and input, the same on both sides.
- Test with a server and two clients as separate processes, through `lag_proxy.py`
  (skill game-playtest, references/godot.md). Also load skill game-architecture (netcode.md).

## Multiplayer facts the network test confirmed
- Server, a moving client and a watching client as separate headless processes over ENet, with
  a dedicated server and with a host that also plays, directly and through `lag_proxy.py`
  (150 ms round trip, 20 ms jitter, 3% loss each way).
- 120 predicted inputs end exactly at the server's position. Under lag about 15-25 inputs are in flight.
- A client flooding 300 inputs in one second gets about 70 applied: one per server tick plus the buffer.
- The watcher's picture of the mover never moves faster than `max_speed` and ends on the mover's position.
  The interpolation delay grows by itself from 100 ms to about 115-290 ms under that lag.
- Snapshots go through the spawner, so a snapshot that overtakes the spawn message is dropped
  quietly instead of logging "Node not found".
- `multiplayer.is_server()` logs an error while a client is still connecting: check the peer's
  connection status first (see `net_player.gd`).
- RPC arguments arrive as plain Variants: validate type and size of everything (`_submit`).
- A SceneTree script has no `multiplayer` property; use `root.multiplayer`.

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

## Open world streaming (world_streamer.gd)
One scene per cell, `res://world/cell_{x}_{z}.tscn`, origin at the cell's low corner.

```gdscript
var world := WorldStreamer.new()
world.cell_size = 128.0
world.shift_distance = 2000.0   # single player only; 0 turns it off
world.focus = player            # not a child of a cell
add_child(world)
while not world.is_area_ready():  # loading screen
	await get_tree().process_frame
```
A cell root keeps changes with `get_state()` / `set_state()`; put `save_state()` into the save and
pass it back to `load_state()`. Save the player with `address_of()`. JSON returns integers as floats.
Design and limits: skill game-architecture, references/open-world.md.
