extends SceneTree
# Loads every script, scene, resource and shader under res:// so that broken ones print errors.
# Run by godot_playtest.py, which reads the log. Plain `--check-only --script` is not a substitute:
# it reports scripts that use autoloads as broken.
func _initialize() -> void:
	await process_frame  # autoloads exist from the first frame
	var files := PackedStringArray()
	_walk("res://", files)
	var count := 0
	var keep: Array[Material] = []
	for path in files:
		if path.get_extension() in ["gd", "tscn", "scn", "tres", "gdshader"]:
			count += 1
			var res := ResourceLoader.load(path)
			if res == null:
				printerr("ERROR: could not load ", path)
			elif res is Shader:
				var material := ShaderMaterial.new()  # shaders compile when a material first uses them
				material.shader = res
				keep.append(material)
			elif res is GDScript and not res.can_instantiate() and not (res.has_method(&"is_abstract") and res.call(&"is_abstract")):
				printerr("ERROR: script did not compile: ", path)
	await process_frame
	print("LOAD_ALL_DONE ", count)
	quit(0)

func _walk(dir: String, out: PackedStringArray) -> void:
	for f in DirAccess.get_files_at(dir):
		out.append(dir.path_join(f))
	for d in DirAccess.get_directories_at(dir):
		if d.begins_with(".") or (dir == "res://" and d == "addons"):
			continue
		_walk(dir.path_join(d), out)
