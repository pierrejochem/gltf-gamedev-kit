# Godot 4 gameplay scripts

Ready-to-copy files in `assets/gdscript/`. All of them pass `tools/test_godot.py` in the kit's
repository against Godot 4.8 (22 checks, headless). They use only APIs present since 4.4.

| File | Gives you | Use |
|---|---|---|
| fps_controller.gd | first-person movement: acceleration, sprint, jump from height and time-to-apex, coyote time, jump buffer, mouse and stick look | attach to a CharacterBody3D with a CollisionShape3D and `Head/Camera3D` |
| locomotion_tree.gd | AnimationTree blending idle, walk, run by speed with synced cycles | `LocomotionTree.build(anim_player, &"Idle", &"Walk", &"Run", 1.5, 4.5)` |
| hitscan.gd | instant-hit ray with collision mask and exclusions | `Hitscan.fire(camera, 100.0, mask, [player.get_rid()])` in `_physics_process` |
| save_game.gd | JSON saves: version, checksum, rename into place, backup | `SaveGame.save("user://slot1.sav", data)`, `SaveGame.load_save(path)` |
| scene_loader.gd | threaded scene loading with progress signals | add as a node, `start(path)`, connect `finished` |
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
