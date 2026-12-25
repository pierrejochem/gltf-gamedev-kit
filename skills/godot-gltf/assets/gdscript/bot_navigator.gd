class_name BotNavigator
extends NavigationAgent3D
## Movement direction for a bot along the navigation mesh, with stuck detection.
## Add as a child of the bot's body. Each physics tick: var direction := next_direction(delta),
## then feed it to the same movement code the player uses.
signal stuck  # no progress for stuck_time: repath, jump, or give up on this goal
@export var stuck_time := 1.0
@export var stuck_distance := 0.3
var _anchor := Vector3.INF
var _timer := 0.0

func go_to(point: Vector3) -> void:
	target_position = point
	_timer = 0.0

func next_direction(delta: float) -> Vector3:
	if is_navigation_finished():
		return Vector3.ZERO
	var here := (get_parent() as Node3D).global_position
	if _anchor.distance_to(here) > stuck_distance:
		_anchor = here
		_timer = 0.0
	else:
		_timer += delta
		if _timer >= stuck_time:
			_timer = 0.0
			stuck.emit()
	var direction := get_next_path_position() - here
	direction.y = 0.0
	return direction.normalized()
