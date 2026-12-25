extends SceneTree
# Exercises the GDScript shipped in skills/godot-gltf/assets/gdscript and the documented glTF calls.
# Run through tools/test_godot.py, which copies those scripts into this project first.
var failures := 0

func check(ok: bool, what: String) -> void:
	print(("ok    " if ok else "FAIL  ") + what)
	if not ok:
		failures += 1

func _initialize() -> void:
	await process_frame
	for action in ["move_left", "move_right", "move_forward", "move_back", "jump", "sprint"]:
		InputMap.add_action(action)
	var world := Node3D.new()
	root.add_child(world)
	var floor_body := StaticBody3D.new()
	var floor_shape := CollisionShape3D.new()
	floor_shape.shape = BoxShape3D.new()
	floor_shape.shape.size = Vector3(100, 1, 100)
	floor_body.add_child(floor_shape)
	floor_body.position.y = -0.5
	world.add_child(floor_body)
	var wall := StaticBody3D.new()
	var wall_shape := CollisionShape3D.new()
	wall_shape.shape = BoxShape3D.new()
	wall_shape.shape.size = Vector3(10, 4, 1)
	wall.add_child(wall_shape)
	wall.position = Vector3(0, 2, -20)
	world.add_child(wall)

	# --- first-person controller ---
	var player := CharacterBody3D.new()
	var capsule := CollisionShape3D.new()
	capsule.shape = CapsuleShape3D.new()
	capsule.position.y = 1.0
	player.add_child(capsule)
	var head := Node3D.new()
	head.name = "Head"
	head.position.y = 1.6
	head.add_child(Camera3D.new())
	player.add_child(head)
	player.set_script(load("res://kit/fps_controller.gd"))
	player.position.y = 0.2
	world.add_child(player)
	for i in 30:
		await physics_frame
	check(player.is_on_floor(), "controller lands on the floor")
	Input.action_press("move_forward")
	for i in 60:
		await physics_frame
	check(absf(player.velocity.length() - 5.0) < 0.05 and player.position.z < -4.0, "walks forward (-Z) at walk speed: %.2f m/s" % player.velocity.length())
	Input.action_press("sprint")
	for i in 30:
		await physics_frame
	check(absf(player.velocity.length() - 8.0) < 0.05, "sprints at sprint speed")
	Input.action_release("sprint")
	Input.action_release("move_forward")
	for i in 30:
		await physics_frame
	check(player.velocity.length() < 0.01, "stops when input is released")
	Input.action_press("jump")
	var top := 0.0
	for i in 90:
		await physics_frame
		top = maxf(top, player.position.y)
		if i == 2:
			Input.action_release("jump")
	check(absf(top - 1.1) < 0.08, "jump apex matches jump_height: %.3f m" % top)
	check(player.is_on_floor(), "lands again")
	player.look(Vector2(PI / 2.0, 10.0))
	check(absf(head.rotation.x + deg_to_rad(89.0)) < 1e-4 and absf(player.rotation.y + PI / 2.0) < 1e-4, "look turns the body and clamps the pitch")
	player.rotation.y = 0.0
	head.rotation.x = 0.0

	# --- hitscan ---
	await physics_frame
	var hit: Dictionary = Hitscan.fire(head, 100.0, 0xFFFFFFFF, [player.get_rid()])
	check(hit.get("collider") == wall and absf(hit.position.z + 19.5) < 0.01, "hitscan hits the wall in front")
	check(Hitscan.fire(head, 5.0, 0xFFFFFFFF, [player.get_rid()]).is_empty(), "hitscan misses beyond its range")

	# --- saves ---
	var path := "user://kit_test_slot.sav"
	for stale in [path, path + ".bak", path + ".tmp"]:
		if FileAccess.file_exists(stale):
			DirAccess.remove_absolute(stale)
	check(SaveGame.load_save(path).is_empty(), "missing save loads as empty")
	check(SaveGame.save(path, {"hp": 5}) == OK and SaveGame.save(path, {"hp": 9, "name": "Ünï"}) == OK, "save twice")
	var data := SaveGame.load_save(path)
	check(data.get("hp") == 9.0 and data.get("name") == "Ünï" and data.get("version") == 1.0, "save loads back")
	var damaged := FileAccess.open(path, FileAccess.WRITE)
	damaged.store_string("not a save")
	damaged.close()
	check(SaveGame.load_save(path).get("hp") == 5.0, "damaged save falls back to the backup")

	# --- audio ---
	GameAudio.set_bus_volume(&"Master", 0.5)
	check(absf(AudioServer.get_bus_volume_db(0) + 20.0) < 1e-4 and not AudioServer.is_bus_mute(0), "slider 0.5 = -20 dB")
	GameAudio.set_bus_volume(&"Master", 0.0)
	check(AudioServer.is_bus_mute(0), "slider 0 mutes")
	GameAudio.set_bus_volume(&"Master", 1.0)
	var streams: Array[AudioStream] = [AudioStreamGenerator.new(), AudioStreamGenerator.new()]
	check(GameAudio.varied(streams).streams_count == 2, "randomizer holds every take")

	# --- runtime glTF load, locomotion blend, export ---
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	var err := doc.append_from_file("res://raw/character.gltf", state)
	var character: Node = doc.generate_scene(state) if err == OK else null
	check(character != null, "GLTFDocument loads a GLB at runtime")
	if character:
		world.add_child(character)
		var anim: AnimationPlayer = character.find_children("*", "AnimationPlayer", true, false)[0]
		var clips := anim.get_animation_list()
		check(clips.size() >= 3, "clips found: %s" % [clips])
		var tree := LocomotionTree.build(anim, &"Idle", &"Walk", &"Run", 1.5, 4.5)
		var skeleton: Skeleton3D = character.find_children("*", "Skeleton3D", true, false)[0]
		tree.set("parameters/blend_position", 0.0)
		for i in 10:
			await process_frame
		var pose_idle := skeleton.get_bone_global_pose(skeleton.get_bone_count() - 1)
		tree.set("parameters/blend_position", 4.5)
		for i in 10:
			await process_frame
		check(not pose_idle.is_equal_approx(skeleton.get_bone_global_pose(skeleton.get_bone_count() - 1)), "blend position changes the pose")
		var out_doc := GLTFDocument.new()
		var out_state := GLTFState.new()
		check(out_doc.append_from_scene(character, out_state) == OK and out_doc.write_to_filesystem(out_state, "user://kit_test_out.glb") == OK, "scene exports to GLB")
		var front := Node3D.new()
		world.add_child(front)
		front.look_at(Vector3(0, 0, 5), Vector3.UP, true)
		check((front.global_basis * Vector3.MODEL_FRONT).is_equal_approx(Vector3(0, 0, 1)), "look_at with use_model_front points the model's +Z at the target")

	# --- threaded scene loading ---
	var packed := PackedScene.new()
	var probe := Node3D.new()
	probe.name = "Probe"
	packed.pack(probe)
	ResourceSaver.save(packed, "user://kit_test_scene.tscn")
	var loader := SceneLoader.new()
	root.add_child(loader)
	var got := []
	loader.finished.connect(func(scene: PackedScene) -> void: got.append(scene))
	loader.failed.connect(func(p: String) -> void: got.append(p))
	loader.start("user://kit_test_scene.tscn")
	for i in 120:
		await process_frame
		if not got.is_empty():
			break
	check(got.size() == 1 and got[0] is PackedScene and got[0].instantiate().name == "Probe", "threaded load delivers the scene")

	# --- bot navigation around a corner ---
	var nav := NavigationMesh.new()  # an L-shaped floor made of three polygons
	nav.vertices = PackedVector3Array([Vector3(0, 0, 0), Vector3(4, 0, 0), Vector3(4, 0, 4), Vector3(0, 0, 4), Vector3(4, 0, 20), Vector3(0, 0, 20), Vector3(20, 0, 16), Vector3(20, 0, 20), Vector3(4, 0, 16)])
	nav.add_polygon(PackedInt32Array([0, 1, 2, 3]))
	nav.add_polygon(PackedInt32Array([3, 2, 8, 4, 5]))
	nav.add_polygon(PackedInt32Array([8, 6, 7, 4]))
	var region := NavigationRegion3D.new()
	region.navigation_mesh = nav
	region.position = Vector3(200, 0, 200)
	world.add_child(region)
	var bot := Node3D.new()
	bot.position = Vector3(202, 0, 202)
	world.add_child(bot)
	var navigator := BotNavigator.new()
	navigator.path_desired_distance = 0.5
	navigator.target_desired_distance = 0.5
	bot.add_child(navigator)
	var stuck_count := [0]
	navigator.stuck.connect(func() -> void: stuck_count[0] += 1)
	for i in 5:
		await physics_frame
	navigator.go_to(Vector3(218, 0, 218))
	var left_floor := false
	for i in 900:
		await physics_frame
		bot.position += navigator.next_direction(1.0 / 60.0) * 4.0 / 60.0
		var local := bot.position - region.position
		if local.x > 4.6 and local.z < 15.4:
			left_floor = true
		if navigator.is_navigation_finished():
			break
	check(navigator.is_navigation_finished() and bot.position.distance_to(Vector3(218, 0, 218)) < 1.0, "bot follows the navigation mesh to its goal")
	check(not left_floor and stuck_count[0] == 0, "bot stays on the walkable floor around the corner")
	navigator.go_to(Vector3(202, 0, 202))
	for i in 90:
		await physics_frame
		navigator.next_direction(1.0 / 60.0)  # the body is not moved: it is stuck
	check(stuck_count[0] == 1, "stuck signal fires when the bot makes no progress")

	# --- remote player interpolation ---
	var interp := RemoteInterpolator.new()
	check(interp.sample(1.0) == Vector3.ZERO, "interpolator with no data returns zero")
	for i in 10:
		interp.push(i * 0.05, Vector3(i, 0, 0))  # 20 snapshots per second, 1 m apart
	check(interp.sample(0.325).is_equal_approx(Vector3(4.5, 0, 0)), "interpolator returns the position 0.1 s ago, between snapshots")
	check(interp.sample(5.0).is_equal_approx(Vector3(9, 0, 0)), "interpolator holds the newest position when data stops")
	var limited := RemoteInterpolator.new()
	limited.max_speed = 10.0
	limited.push(0.0, Vector3.ZERO)
	limited.push(0.05, Vector3.ZERO)
	limited.sample(1.0)
	limited.push(1.0, Vector3(8, 0, 0))  # packets resume after a long gap with the player 8 m away
	var glide := limited.sample(1.2)
	check(glide.x > 1.5 and glide.x < 2.5 and limited.sample(3.0).is_equal_approx(Vector3(8, 0, 0)), "interpolator glides to a late position instead of jumping, then arrives")
	var session_node := NetSession.new()
	root.add_child(session_node)
	check(session_node.has_signal("server_lost") and session_node.join("127.0.0.1", 1) == OK, "session exposes server loss and starts a client")
	session_node.leave()

	# --- open world streaming ---
	DirAccess.make_dir_recursive_absolute("user://cells")
	for x in range(-2, 9):
		for z in range(-2, 3):
			var cell := Node3D.new()
			cell.set_script(load("res://cell_probe.gd"))
			var cell_scene := PackedScene.new()
			cell_scene.pack(cell)
			ResourceSaver.save(cell_scene, "user://cells/cell_%d_%d.tscn" % [x, z])
			cell.free()
	var hiker := Node3D.new()
	hiker.position = Vector3(5, 0, 5)
	root.add_child(hiker)
	var streamer := WorldStreamer.new()
	streamer.cell_path = "user://cells/cell_{x}_{z}.tscn"
	streamer.cell_size = 10.0
	streamer.load_radius = 1
	streamer.unload_radius = 2
	streamer.adds_per_frame = 2
	streamer.focus = hiker
	root.add_child(streamer)
	await process_frame
	await process_frame
	check(streamer.loaded_cells().size() <= 4, "streamer adds only a few cells per frame")
	await settle(streamer)
	check(streamer.loaded_cells().size() == 9 and streamer.is_area_ready(1), "streamer loads the ring around the focus: %d cells" % streamer.loaded_cells().size())
	check(streamer.cell_node(Vector2i(1, -1)).position == Vector3(10, 0, -10), "cells are placed on the grid")
	streamer.cell_node(Vector2i(-1, 0)).opened = true
	hiker.position.x = 15.0
	await settle(streamer)
	check(streamer.cell_node(Vector2i(-1, 0)) != null, "one cell over keeps the old cells (hysteresis)")
	hiker.position.x = 35.0
	await settle(streamer)
	check(streamer.cell_node(Vector2i(-1, 0)) == null and streamer.cell_node(Vector2i(4, 0)) != null, "far cells unload, cells ahead load")
	var saved: Dictionary = JSON.parse_string(JSON.stringify(streamer.save_state()))
	hiker.position.x = 5.0
	await settle(streamer)
	check(streamer.cell_node(Vector2i(-1, 0)).opened, "a changed cell comes back as it was left")
	streamer.cell_node(Vector2i(-1, 0)).opened = false
	streamer.load_state(saved)
	check(streamer.cell_node(Vector2i(-1, 0)).opened, "cell state survives a JSON save and applies to loaded cells")
	streamer.shift_distance = 30.0
	var shifts: Array[Vector3] = []
	streamer.origin_shifted.connect(func(offset: Vector3) -> void: shifts.append(offset))
	var far_cell := streamer.cell_of(Vector3(55, 0, 5))
	hiker.position.x = 55.0
	await settle(streamer)
	check(shifts.size() == 1 and hiker.position.is_equal_approx(Vector3(5, 0, 5)) and streamer.origin_cell == Vector2i(5, 0), "origin shifts by whole cells and takes the focus along")
	check(streamer.cell_of(hiker.global_position) == far_cell and streamer.cell_node(far_cell).position == Vector3.ZERO, "cell numbers stay the same across a shift")
	var where := streamer.address_of(hiker.global_position)
	check(streamer.position_of(where.cell, where.offset).is_equal_approx(hiker.global_position), "an address (cell and offset) gives back the position")
	hiker.position = Vector3(500, 0, 5)
	await settle(streamer)
	check(streamer.loaded_cells().is_empty() and streamer.is_area_ready(1), "outside the world nothing loads and nothing blocks")
	streamer.queue_free()
	hiker.queue_free()

	print("GODOT_TESTS ", "FAILED %d" % failures if failures else "PASSED")
	quit(1 if failures else 0)

func settle(streamer: WorldStreamer) -> void:
	for i in 600:
		await process_frame
		if i > 5 and streamer.is_idle():
			return
