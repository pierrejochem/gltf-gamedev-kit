extends SceneTree
# Runs a scene, holds input actions, and records what changed. Run by godot_playtest.py.
# User arguments (after --): --scene res://x.tscn --actions a,b --frames 60 --warmup 30
#                            --watch NodePath:property[:subproperty] (use . for the scene root) --out /abs/dir
func _initialize() -> void:
	var a := _args()
	var result := {"failures": [], "setup": [], "actions": []}  # setup = the test was asked wrongly
	await process_frame
	var scene: String = a.get("scene", ProjectSettings.get_setting("application/run/main_scene", ""))
	if scene == "" or change_scene_to_file(scene) != OK:
		result.failures.append("cannot open scene '%s'" % scene)
		return _finish(result)
	for i in int(a.get("warmup", "30")):
		await physics_frame
	if current_scene == null:
		result.failures.append("scene did not start")
		return _finish(result)
	var visual := DisplayServer.get_name() != "headless"
	var out: String = a.get("out", OS.get_user_data_dir())
	var watch: String = a.get("watch", "")
	result["watch_before"] = str(_read(watch))
	var before: Image = await _shot(out.path_join("before.png")) if visual else null
	for action in str(a.get("actions", "")).split(",", false):
		if InputMap.has_action(action):
			Input.action_press(action)
			result.actions.append(action)
		else:
			var known := InputMap.get_actions().filter(func(n: StringName) -> bool: return not String(n).begins_with("ui_"))
			result.setup.append("unknown input action '%s'. Project actions: %s" % [action, known])
	print("PLAYTEST_INPUT_START")
	for i in int(a.get("frames", "60")):
		await physics_frame
	var after: Image = await _shot(out.path_join("input.png")) if visual else null
	for action in result.actions:
		Input.action_release(action)
	result["watch_after"] = str(_read(watch))
	if watch != "":
		if _read(watch) == null:
			result.setup.append("watch target '%s' not found. Use NodePath:property, '.' for the scene root, e.g. Player:position or .:score. %s" % [watch, _candidates()])
		elif result.watch_before == result.watch_after and not result.actions.is_empty():
			result.failures.append("input did not change %s" % watch)
	if visual:
		result["colours"] = _colours(after)
		if result.colours < 2:
			result.failures.append("picture looks blank")
		if watch == "" and not result.actions.is_empty() and before.get_data() == after.get_data():
			result.failures.append("input changed nothing on screen")
	else:
		result["note"] = "headless: no picture checked"
	result["fps"] = Performance.get_monitor(Performance.TIME_FPS)
	result["draw_calls"] = Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
	result["objects"] = Performance.get_monitor(Performance.OBJECT_COUNT)
	_finish(result)

func _finish(result: Dictionary) -> void:
	print("PLAYTEST_RESULT ", JSON.stringify(result))
	quit(2 if not result.setup.is_empty() else 1 if not result.failures.is_empty() else 0)

func _args() -> Dictionary:
	var d := {}
	var raw := OS.get_cmdline_user_args()
	for i in range(0, raw.size() - 1):
		if raw[i].begins_with("--"):
			d[raw[i].substr(2)] = raw[i + 1]
	return d

func _read(watch: String) -> Variant:
	if watch == "" or current_scene == null:
		return null
	var parts := watch.split(":", true, 1)
	if parts.size() != 2:
		return null
	var node := current_scene if parts[0] in ["", "."] else current_scene.get_node_or_null(parts[0])
	if node == null:
		node = current_scene.find_child(parts[0], true, false)
	return node.get_indexed(parts[1]) if node else null

func _candidates() -> String:
	var nodes: Array[String] = []
	for node in current_scene.find_children("*", "Node3D", true, false).slice(0, 20):
		nodes.append(String(current_scene.get_path_to(node)))
	var variables: Array[String] = []
	var script: Script = current_scene.get_script()
	if script:
		for property in script.get_script_property_list():
			if property.type == TYPE_OBJECT:
				variables.append(".:" + property.name)
	return "3D nodes in the scene: %s. Object variables on the root script: %s" % [nodes, variables]

func _shot(path: String) -> Image:
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	img.save_png(path)
	return img

func _colours(img: Image) -> int:
	var small: Image = img.duplicate()
	small.resize(64, 64, Image.INTERPOLATE_NEAREST)
	var seen := {}
	for y in 64:
		for x in 64:
			var c := small.get_pixel(x, y)
			seen[Vector3i(int(c.r * 31), int(c.g * 31), int(c.b * 31))] = true
	return seen.size()
