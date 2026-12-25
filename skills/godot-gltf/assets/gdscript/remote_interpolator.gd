class_name RemoteInterpolator
extends RefCounted
## Smooths another player's movement: keeps the positions received and returns where the player
## was a short time ago, interpolated between two of them. Late or lost packets then show as a
## small delay instead of stutter.
## Usage: net_player.snapshot.connect(func(p): interpolator.push(now, p)); each frame:
## visual.global_position = interpolator.sample(now), with now = Time.get_ticks_usec() / 1e6.
var delay := 0.1  # seconds in the past; about two snapshot intervals plus jitter
var _buffer: Array = []  # [arrival time, position]

func push(time: float, position: Vector3) -> void:
	_buffer.append([time, position])
	if _buffer.size() > 64:
		_buffer.pop_front()

## Position at (time - delay). Holds the newest position when the buffer runs dry.
func sample(time: float) -> Vector3:
	if _buffer.is_empty():
		return Vector3.ZERO
	var at := time - delay
	while _buffer.size() > 2 and _buffer[1][0] <= at:
		_buffer.pop_front()
	var a: Array = _buffer[0]
	var b: Array = _buffer[mini(1, _buffer.size() - 1)]
	var span: float = b[0] - a[0]
	if span <= 0.0:
		return b[1]
	return (a[1] as Vector3).lerp(b[1], clampf((at - a[0]) / span, 0.0, 1.0))
