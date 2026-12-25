class_name NetPlayer
extends Node3D
## Server-authoritative movement with client prediction and reconciliation.
## The node exists at the same path on the server and on every client (NetSpawner does that);
## owner_id is the peer that controls it. Movement is a pure function of (position, input) at a
## fixed step, so the client and the server compute the same result.
## Server: buffers each player's inputs, applies exactly one per physics tick (which is also the
## speed-hack limit) and broadcasts the state at a fixed rate. The host may own a player too.
signal snapshot(server_position: Vector3)  # on clients, for players they do not own: feed a RemoteInterpolator
@export var owner_id := 1
@export var speed := 5.0
@export var snapshot_every := 2  # physics ticks between state broadcasts: 2 = 30 per second at 60 ticks
const STEP := 1.0 / 60.0
const MAX_BUFFERED_INPUTS := 12  # about 0.2 s; more than that is dropped, oldest first
var rejected := 0  # packets from peers that do not own this player
var _sequence := 0
var _pending: Array = []  # owning client: [sequence, move] sent but not yet acknowledged
var _buffer: Array = []  # server: [sequence, move] received but not yet applied
var _last_queued := 0
var _last_processed := 0
var _tick := 0

static func simulate(from: Vector3, move: Vector2, move_speed: float) -> Vector3:
	var clamped := move.limit_length(1.0)  # never trust the size of an input
	return from + Vector3(clamped.x, 0.0, clamped.y) * move_speed * STEP

func _is_live_server() -> bool:
	var peer := multiplayer.multiplayer_peer
	return peer != null and peer.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED and multiplayer.is_server()

func _physics_process(_delta: float) -> void:
	if not _is_live_server():
		return
	if not _buffer.is_empty():
		var entry: Array = _buffer.pop_front()
		position = simulate(position, entry[1], speed)
		_last_processed = entry[0]
	_tick += 1
	if _tick % maxi(snapshot_every, 1) == 0:
		var spawner := get_parent() as NetSpawner
		if spawner:  # through the spawner, so peers that have not created this player yet ignore it quietly
			spawner.send_state(owner_id, _last_processed, position)
		else:
			_state.rpc(_last_processed, position)

## The controlling peer calls this once per physics tick, also with Vector2.ZERO while standing
## still. The steady stream is what lets a lost acknowledgement be replaced by the next one.
func local_input(move: Vector2) -> void:
	_sequence += 1
	if _is_live_server():  # the host's own player: no network in between
		_buffer.append([_sequence, move])
		return
	_pending.append([_sequence, move])
	position = simulate(position, move, speed)  # predict immediately
	_submit.rpc_id(1, _pending.slice(maxi(_pending.size() - 6, 0)))  # resend recent inputs: loss costs nothing

@rpc("any_peer", "call_remote", "unreliable_ordered")
func _submit(inputs: Array) -> void:
	if not multiplayer.is_server():
		return
	if multiplayer.get_remote_sender_id() != owner_id:
		rejected += 1
		return
	for entry: Variant in inputs.slice(0, 8):
		var valid: bool = entry is Array and entry.size() == 2 and entry[0] is int and entry[1] is Vector2
		if valid and entry[0] > _last_queued:  # inputs lost for good are skipped, never waited for
			_buffer.append([entry[0], entry[1]])
			_last_queued = entry[0]
	while _buffer.size() > MAX_BUFFERED_INPUTS:
		_buffer.pop_front()

@rpc("authority", "call_remote", "unreliable_ordered")
func _state(sequence: int, server_position: Vector3) -> void:
	apply_state(sequence, server_position)

func apply_state(sequence: int, server_position: Vector3) -> void:
	if multiplayer.get_unique_id() != owner_id:
		position = server_position  # someone else's player: draw it through a RemoteInterpolator
		snapshot.emit(server_position)
		return
	while not _pending.is_empty() and _pending[0][0] <= sequence:
		_pending.pop_front()
	var replayed := server_position  # rewind to the server's result, replay what it has not seen yet
	for entry: Array in _pending:
		replayed = simulate(replayed, entry[1], speed)
	position = replayed

## Inputs in flight. While connected this stays near the round trip time in ticks; it is not a leak.
func unacknowledged() -> int:
	return _pending.size()
