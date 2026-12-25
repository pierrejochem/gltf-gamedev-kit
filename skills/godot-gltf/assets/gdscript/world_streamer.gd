class_name WorldStreamer
extends Node3D
## Open world in grid cells: one scene per cell, loaded on a background thread around `focus`,
## freed when far away, with changed state kept and optional origin shifting.
## A cell scene has its origin at the cell's low-X, low-Z corner and spans 0..cell_size.
## A cell root may offer get_state() -> Dictionary and set_state(Dictionary); use JSON-safe values.

signal cell_loaded(cell: Vector2i, node: Node3D)
signal cell_unloaded(cell: Vector2i)
## Everything moved by `offset`. Move whatever the streamer does not know about.
signal origin_shifted(offset: Vector3)

@export var focus: Node3D
@export var cell_path := "res://world/cell_{x}_{z}.tscn"
@export var cell_size := 64.0
@export var load_radius := 2    ## cells in every direction
@export var unload_radius := 3  ## larger than load_radius, so walking a border does not reload
@export var max_loading := 4    ## background requests in flight
@export var adds_per_frame := 1 ## instancing runs on the main thread: spread it
@export var shift_distance := 0.0 ## shift the origin beyond this distance in metres; 0 = never
@export var shift_nodes: Array[Node3D] = [] ## moved with the world, besides cells and focus

var origin_cell := Vector2i.ZERO ## world cell that lies at the scene origin
var _cells := {}   # Vector2i -> Node3D
var _loading := {} # Vector2i -> path
var _missing := {} # Vector2i -> true: no scene there, or it failed to load
var _state := {}   # "x,z" -> Dictionary

func cell_of(point: Vector3) -> Vector2i:
	var local := to_local(point)
	return origin_cell + Vector2i(floori(local.x / cell_size), floori(local.z / cell_size))

## Position as cell and offset inside it: stays valid across origin shifts, so save this.
func address_of(point: Vector3) -> Dictionary:
	var cell := cell_of(point)
	return {"cell": cell, "offset": to_local(point) - _corner(cell)}

func position_of(cell: Vector2i, offset: Vector3) -> Vector3:
	return to_global(_corner(cell) + offset)

func cell_node(cell: Vector2i) -> Node3D:
	return _cells.get(cell)

func loaded_cells() -> Array:
	return _cells.keys()

func is_idle() -> bool:
	if not _loading.is_empty():
		return false
	return focus == null or _wanted(cell_of(focus.global_position)).is_empty()

## True when every existing cell within `radius` of the focus is in: end the loading screen.
func is_area_ready(radius := 1) -> bool:
	if focus == null:
		return false
	var center := cell_of(focus.global_position)
	for x in range(center.x - radius, center.x + radius + 1):
		for z in range(center.y - radius, center.y + radius + 1):
			var cell := Vector2i(x, z)
			if not _cells.has(cell) and not _missing.has(cell) and ResourceLoader.exists(_path(cell)):
				return false
	return true

## State of all changed cells, loaded ones included. Safe to put into a JSON save.
func save_state() -> Dictionary:
	for cell: Vector2i in _cells:
		_keep(cell)
	return _state.duplicate(true)

func load_state(saved: Dictionary) -> void:
	_state = saved.duplicate(true)
	for cell: Vector2i in _cells:
		_apply(cell)

func _process(_delta: float) -> void:
	if focus == null:
		return
	if shift_distance > 0.0:
		_shift_if_far()
	var center := cell_of(focus.global_position)
	for cell: Vector2i in _cells.keys():
		if _distance(cell, center) > maxi(unload_radius, load_radius):
			_keep(cell)
			_cells[cell].queue_free()
			_cells.erase(cell)
			cell_unloaded.emit(cell)
	_collect(center)
	for cell: Vector2i in _wanted(center):
		if _loading.size() >= max_loading:
			break
		var path := _path(cell)
		if ResourceLoader.exists(path) and ResourceLoader.load_threaded_request(path) == OK:
			_loading[cell] = path
		else:
			_missing[cell] = true # edge of the world

func _collect(center: Vector2i) -> void:
	var added := 0
	var waiting: Array = _loading.keys()
	waiting.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return (a - center).length_squared() < (b - center).length_squared())
	for cell: Vector2i in waiting:
		var path: String = _loading[cell]
		var status := ResourceLoader.load_threaded_get_status(path)
		if status == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			continue
		var wanted := _distance(cell, center) <= maxi(unload_radius, load_radius)
		if status == ResourceLoader.THREAD_LOAD_LOADED and wanted and added >= adds_per_frame:
			continue
		_loading.erase(cell)
		if status != ResourceLoader.THREAD_LOAD_LOADED:
			push_error("WorldStreamer: cannot load %s" % path)
			_missing[cell] = true
			continue
		var scene := ResourceLoader.load_threaded_get(path) as PackedScene # always take it, to free the request
		if not wanted or scene == null:
			continue
		var node := scene.instantiate() as Node3D
		node.position = _corner(cell)
		_cells[cell] = node
		add_child(node)
		_apply(cell)
		added += 1
		cell_loaded.emit(cell, node)

# cells within load_radius that are neither in, on the way, nor known to be empty; nearest first
func _wanted(center: Vector2i) -> Array:
	var result: Array = []
	for x in range(center.x - load_radius, center.x + load_radius + 1):
		for z in range(center.y - load_radius, center.y + load_radius + 1):
			var cell := Vector2i(x, z)
			if not _cells.has(cell) and not _loading.has(cell) and not _missing.has(cell):
				result.append(cell)
	result.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return (a - center).length_squared() < (b - center).length_squared())
	return result

func _shift_if_far() -> void:
	var local := to_local(focus.global_position)
	if Vector2(local.x, local.z).length() <= maxf(shift_distance, cell_size * 1.5): # less would shift back and forth
		return
	var cells := Vector2i(floori(local.x / cell_size), floori(local.z / cell_size))
	var offset := Vector3(-cells.x * cell_size, 0.0, -cells.y * cell_size)
	origin_cell += cells
	var moved: Array[Node3D] = shift_nodes.duplicate()
	if not moved.has(focus):
		moved.append(focus)
	for node: Node3D in _cells.values():
		moved.append(node)
	for node in moved:
		node.global_position += global_basis * offset
		node.reset_physics_interpolation()
	origin_shifted.emit(global_basis * offset)

func _keep(cell: Vector2i) -> void:
	if _cells[cell].has_method("get_state"):
		_state["%d,%d" % [cell.x, cell.y]] = _cells[cell].get_state()

func _apply(cell: Vector2i) -> void:
	var key := "%d,%d" % [cell.x, cell.y]
	if _state.has(key) and _cells[cell].has_method("set_state"):
		_cells[cell].set_state(_state[key])

func _corner(cell: Vector2i) -> Vector3:
	var relative := cell - origin_cell
	return Vector3(relative.x * cell_size, 0.0, relative.y * cell_size)

func _distance(a: Vector2i, b: Vector2i) -> int:
	return maxi(absi(a.x - b.x), absi(a.y - b.y))

func _path(cell: Vector2i) -> String:
	return cell_path.format({"x": cell.x, "z": cell.y})
