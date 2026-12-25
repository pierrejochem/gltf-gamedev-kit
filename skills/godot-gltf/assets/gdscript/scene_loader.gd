class_name SceneLoader
extends Node
## Loads a scene on a background thread so a loading screen keeps animating.
signal progress(fraction: float)
signal finished(scene: PackedScene)
signal failed(path: String)
var _path := ""

func start(path: String) -> void:
	_path = path
	if ResourceLoader.load_threaded_request(path) != OK:
		_path = ""
		failed.emit(path)

func _process(_delta: float) -> void:
	if _path == "":
		return
	var fraction := []
	match ResourceLoader.load_threaded_get_status(_path, fraction):
		ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			progress.emit(fraction[0])
		ResourceLoader.THREAD_LOAD_LOADED:
			var path := _path
			_path = ""
			finished.emit(ResourceLoader.load_threaded_get(path))
		_:
			var path := _path
			_path = ""
			failed.emit(path)
