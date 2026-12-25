class_name NetPlayer
extends Node3D
## Server-authoritative movement with client prediction and reconciliation.
## The node exists at the same path on the server and on every client; owner_id is the peer
## that controls it. Movement is a pure function of (position, input) at a fixed step, so the
## client and the server compute the same result.
## Dedicated-server layout: the server owns no player of its own (local_input sends to peer 1).
## The server answers each input packet with the state; there is no separate snapshot tick.
signal snapshot(server_position: Vector3)  # on clients, for players they do not own: feed a RemoteInterpolator
@export var owner_id := 1
@export var speed := 5.0
const STEP := 1.0 / 60.0
const MAX_BANKED_INPUTS := 30.0
var rejected := 0  # packets from peers that do not own this player
var _sequence := 0
var _pending: Array = []  # [sequence, move] sent but not yet acknowledged
var _last_processed := 0
var _allowance := MAX_BANKED_INPUTS

static func simulate(from: Vector3, move: Vector2, move_speed: float) -> Vector3:
	var clamped := move.limit_length(1.0)  # never trust the size of an input
	return from + Vector3(clamped.x, 0.0, clamped.y) * move_speed * STEP

func _physics_process(_delta: float) -> void:
	var peer := multiplayer.multiplayer_peer
	if peer and peer.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED and multiplayer.is_server():
		_allowance = minf(_allowance + 1.0, MAX_BANKED_INPUTS)  # one input per tick: stops speed hacks

## Owning client: call once per physics tick, also with Vector2.ZERO while standing still. The
## steady stream is what lets a lost acknowledgement be replaced by the next one.
func local_input(move: Vector2) -> void:
	_sequence += 1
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
		if valid and entry[0] > _last_processed and _allowance >= 1.0:  # inputs lost for good are skipped
			_allowance -= 1.0
			position = simulate(position, entry[1], speed)
			_last_processed = entry[0]
	_state.rpc(_last_processed, position)

@rpc("authority", "call_remote", "unreliable_ordered")
func _state(sequence: int, server_position: Vector3) -> void:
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
