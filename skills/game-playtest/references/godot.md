# Testing Godot 4 projects

Everything here was run with Godot 4.8-stable on Linux. Check older versions before relying on it.

## Commands
| Goal | Command | Notes |
|---|---|---|
| Import assets, build the class cache | `godot --headless --path P --import` | run first on a fresh clone or CI |
| Run N frames and quit | `godot --headless --path P --quit-after 120` | exit code is 0 even when scripts error: read the log |
| Run a test script | `godot --headless --path P --script res://tests/run.gd` | script extends SceneTree; absolute paths outside the project also work |
| Pass your own arguments | `... --script x.gd -- --level 3` | read with `OS.get_cmdline_user_args()` |
| Dump the API of the installed version | `godot --headless --doctool DIR` | XML under DIR/doc/classes |
| Export | `godot --headless --path P --export-release "Preset" out` | needs export templates installed |

**Do not use `--check-only --script file.gd` as a project check.** It compiles one file without
the project's autoloads, so every script that mentions an autoload fails with "Identifier not
found", and the exit code can be 0 despite errors. `scripts/godot_load_all.gd` loads everything
inside the running project instead.

`--headless` has no renderer: no screenshots, and shader errors never appear. For pictures run
with a display. On a machine without one: `xvfb-run -a godot --rendering-driver opengl3 ...`
(software OpenGL, the Compatibility renderer). `godot_playtest.py` does this automatically.
Vulkan renderers (Forward+, Mobile) need a real GPU or a software Vulkan driver.

Errors to search the log for: `SCRIPT ERROR`, `SHADER ERROR`, `ERROR:`. Lines about leaked
instances or RIDs at exit come from the engine shutting down and can be ignored.

## A test script
```gdscript
extends SceneTree

func _initialize() -> void:
	await process_frame                      # autoloads are in the tree from the first frame
	change_scene_to_file("res://main.tscn")
	for i in 30:
		await physics_frame
	var player: Node3D = current_scene.get_node("Player")
	var start := player.global_position
	Input.action_press("move_forward")       # simulated input: seen by Input.is_action_pressed
	for i in 60:
		await physics_frame
	Input.action_release("move_forward")
	var ok := start.distance_to(player.global_position) > 1.0
	print("moved: ", ok)
	quit(0 if ok else 1)                     # your own exit code is reliable
```
- `Input.action_press` does not create input events: `_input` / `_unhandled_input` callbacks do
  not fire. For those, build an event and call `Input.parse_input_event(event)`.
- Screenshot (needs a display):
  `await RenderingServer.frame_post_draw` then `root.get_texture().get_image().save_png(path)`.
- Measurements: `Performance.get_monitor(Performance.TIME_FPS)`,
  `RENDER_TOTAL_DRAW_CALLS_IN_FRAME`, `OBJECT_COUNT`, `MEMORY_STATIC`.
- Deterministic runs: `seed(1234)`, fixed physics tick, no reliance on wall-clock time.

## Traps in test scripts
- Under `--headless` the `RenderingServer.frame_pre_draw` and `frame_post_draw` signals never
  fire: awaiting them hangs. Check `DisplayServer.get_name() != "headless"` first.
- `physics_frame` fires before the nodes' `_physics_process` of that tick, so a value read right
  after the await is one tick old. A rendered frame can contain zero or two physics ticks.
- Scripts with `class_name` resolve only after one `--import` run.

## Multiplayer
`godot_playtest.py` runs one process. For a networked game start the processes yourself:
```
godot --headless --path P -- --server &                                   # your game's own arguments
python3 scripts/lag_proxy.py 7778 7777 --delay-ms 75 --jitter-ms 20 --loss 0.03 &
godot --headless --path P --script res://tests/client_probe.gd -- --port 7778   # one per player
```
Each probe drives input, prints what it measured and quits with its own exit code; the server
needs an end condition too. Compare final positions between server and clients, check that the
own player moves on the first tick, and send several packets when testing a rejection (one
unreliable packet can simply be lost). Stop every process you started. A two-process example:
`tools/godot_tests/net_test.gd` in the kit's repository.

## Unit tests
GUT and GdUnit4 are the common add-ons (install under `addons/`; check their docs for the
command line of the installed version). For a small project, plain SceneTree scripts like the
one above, one per feature, with `quit(1)` on failure are enough for CI.

## CI
Download the engine build that matches `config/features` in project.godot, run `--import`,
then the test scripts headless. Cache the `.godot` folder between runs. Never commit `.godot`; do commit the `.uid` files next to
scripts. Add `.claude/playtest/` to `.gitignore`.
