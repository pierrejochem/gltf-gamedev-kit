class_name RemoteInterpolator
extends RefCounted
## Smooths another player's movement: keeps the positions received and returns where the player
## was a short time ago, interpolated between two of them. Late or lost packets then show as a
## small delay instead of stutter.
## NetPlayerView uses it; on its own: push(now, position) for each received position, and each
## frame draw at sample(now), with now = Time.get_ticks_usec() / 1e6.
var delay := 0.1  # least seconds in the past; grows by itself when packets arrive unevenly
var _buffer: Array = []  # [arrival time, position]
var max_speed := 0.0  # metres per second the drawn position may move; 0 = no limit. About 3x the top speed
var _gap := 0.0  # smoothed time between arrivals
var _shown := Vector3.ZERO
var _shown_time := -1.0
var _gap_deviation := 0.0

func push(time: float, position: Vector3) -> void:
	if not _buffer.is_empty():
		var gap: float = time - _buffer[-1][0]
		if _gap == 0.0:
			_gap = gap
		_gap_deviation += 0.1 * (absf(gap - _gap) - _gap_deviation)
		_gap += 0.1 * (gap - _gap)
	_buffer.append([time, position])
	if _buffer.size() > 64:
		_buffer.pop_front()

func is_empty() -> bool:
	return _buffer.is_empty()

## Two arrival gaps plus three deviations, so one late or lost packet does not empty the buffer.
func current_delay() -> float:
	return clampf(2.0 * _gap + 3.0 * _gap_deviation, delay, 0.5)

## Position to draw at `time`: where the player was current_delay() ago. When packets stop for a
## while it holds the newest position; when they resume, max_speed turns the catch-up into a
## short fast glide instead of a jump.
func sample(time: float) -> Vector3:
	if _buffer.is_empty():
		return Vector3.ZERO
	var at := time - current_delay()
	while _buffer.size() > 2 and _buffer[1][0] <= at:
		_buffer.pop_front()
	var a: Array = _buffer[0]
	var b: Array = _buffer[mini(1, _buffer.size() - 1)]
	var span: float = b[0] - a[0]
	var target: Vector3 = b[1] if span <= 0.0 else (a[1] as Vector3).lerp(b[1], clampf((at - a[0]) / span, 0.0, 1.0))
	if max_speed > 0.0 and _shown_time >= 0.0:
		target = _shown.move_toward(target, max_speed * maxf(time - _shown_time, 0.0))
	_shown = target
	_shown_time = time
	return target
