class_name SaveGame
## JSON saves with a version, a checksum, replace-by-rename and a backup file.
## Never load() player-supplied .tres, .res or .scn files: resources can carry scripts that run on load.
## JSON has one number type: integers come back as floats.
const VERSION := 1

static func save(path: String, data: Dictionary) -> Error:
	data["version"] = VERSION
	var body := JSON.stringify(data)
	var tmp := path + ".tmp"
	var file := FileAccess.open(tmp, FileAccess.WRITE)
	if file == null:
		return FileAccess.get_open_error()
	file.store_line(body.sha256_text())
	file.store_string(body)
	file.close()
	if FileAccess.file_exists(path):
		DirAccess.rename_absolute(path, path + ".bak")
	return DirAccess.rename_absolute(tmp, path)

## Returns {} when neither the save nor its backup is intact.
static func load_save(path: String) -> Dictionary:
	for candidate: String in [path, path + ".bak"]:
		if not FileAccess.file_exists(candidate):
			continue
		var text := FileAccess.get_file_as_string(candidate)
		var cut := text.find("\n")
		if cut < 0 or text.substr(cut + 1).sha256_text() != text.substr(0, cut):
			continue
		var data: Variant = JSON.parse_string(text.substr(cut + 1))
		if data is Dictionary and int(data.get("version", 0)) <= VERSION:
			return data
	return {}
