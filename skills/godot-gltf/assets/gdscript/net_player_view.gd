class_name NetPlayerView
extends Node3D
## What players see of a NetPlayer (this node's parent). Put the character model under it.
## Your own player follows its predicted position at once. Other players are drawn slightly in
## the past and interpolated, so uneven packet arrival does not show as stutter.
var _interpolator: RemoteInterpolator

func _ready() -> void:
	var player := get_parent() as NetPlayer
	if multiplayer.is_server() or player.owner_id == multiplayer.get_unique_id():
		return  # stays attached to the parent
	top_level = true
	global_position = player.global_position
	_interpolator = RemoteInterpolator.new()
	_interpolator.max_speed = player.speed * 3.0
	player.snapshot.connect(func(at: Vector3) -> void: _interpolator.push(_now(), at))

func _process(_delta: float) -> void:
	if _interpolator and not _interpolator.is_empty():
		global_position = _interpolator.sample(_now())

func _now() -> float:
	return Time.get_ticks_usec() / 1000000.0
