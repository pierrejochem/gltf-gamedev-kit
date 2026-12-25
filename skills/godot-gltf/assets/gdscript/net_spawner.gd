class_name NetSpawner
extends Node
## Creates and removes one NetPlayer per connected peer, on the server and on every client.
## Put one at the same path in the scene on all sides; players become its children, named by
## peer id. Server: call start_server() after NetSession.host(). Clients need no call.
signal player_spawned(player: NetPlayer)
signal player_despawned(id: int)
@export var player_scene: PackedScene  # optional: a scene whose root is a NetPlayer
@export var spawn_points: Array[Vector3] = [Vector3(-1.5, 0, 0), Vector3(1.5, 0, 0), Vector3(0, 0, -1.5), Vector3(0, 0, 1.5)]
var _next_spawn := 0

func _ready() -> void:
	multiplayer.peer_connected.connect(_on_peer_connected)
	multiplayer.peer_disconnected.connect(_on_peer_disconnected)
	multiplayer.server_disconnected.connect(clear)

## include_host: the hosting player also gets a player (peer id 1).
func start_server(include_host := false) -> void:
	if include_host:
		_add(1, _take_spawn_point())

func player(id: int) -> NetPlayer:
	return get_node_or_null(str(id)) as NetPlayer

func clear() -> void:
	for child in get_children():
		_remove(int(String(child.name)))

func _take_spawn_point() -> Vector3:
	var point := spawn_points[_next_spawn % spawn_points.size()]
	_next_spawn += 1
	return point

func _on_peer_connected(id: int) -> void:
	if not multiplayer.is_server():
		return
	for child in get_children():  # the newcomer learns about everyone already here
		_spawn.rpc_id(id, int(String(child.name)), (child as Node3D).position)
	var point := _take_spawn_point()
	_add(id, point)
	_spawn.rpc(id, point)

func _on_peer_disconnected(id: int) -> void:
	if multiplayer.is_server() and player(id):
		_remove(id)
		_despawn.rpc(id)

@rpc("authority", "call_remote", "reliable")
func _spawn(id: int, at: Vector3) -> void:
	_add(id, at)

@rpc("authority", "call_remote", "reliable")
func _despawn(id: int) -> void:
	_remove(id)

## Called by NetPlayer on the server. A snapshot can overtake the reliable spawn message, or
## arrive after a despawn: such states are dropped here instead of logging engine errors.
func send_state(id: int, sequence: int, at: Vector3) -> void:
	_state_for.rpc(id, sequence, at)

@rpc("authority", "call_remote", "unreliable_ordered")
func _state_for(id: int, sequence: int, at: Vector3) -> void:
	var node := player(id)
	if node:
		node.apply_state(sequence, at)

func _add(id: int, at: Vector3) -> void:
	if player(id):
		return
	var node: NetPlayer = player_scene.instantiate() if player_scene else NetPlayer.new()
	node.name = str(id)
	node.owner_id = id
	node.position = at
	add_child(node)
	player_spawned.emit(node)

func _remove(id: int) -> void:
	var node := player(id)
	if node:
		remove_child(node)
		node.queue_free()
		player_despawned.emit(id)
