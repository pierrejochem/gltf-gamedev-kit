extends CharacterBody3D
## First-person controller: mouse and stick look, acceleration, coyote time, jump buffer.
## Scene: CharacterBody3D (this script) > CollisionShape3D (capsule) and Head (Node3D) > Camera3D.
## Input actions: move_left, move_right, move_forward, move_back, jump, sprint.
## Optional for gamepads: look_left, look_right, look_up, look_down.
@export var walk_speed := 5.0
@export var sprint_speed := 8.0
@export var acceleration := 40.0
@export var air_acceleration := 8.0
@export var jump_height := 1.1
@export var time_to_apex := 0.35
@export var fall_gravity_scale := 1.4
@export var coyote_time := 0.1
@export var jump_buffer := 0.1
@export var mouse_sensitivity := 0.0022  # radians per mouse count
@export var stick_sensitivity := 3.0  # radians per second at full tilt
@onready var head: Node3D = $Head
var _gravity := 0.0
var _jump_velocity := 0.0
var _since_floor := 1.0
var _since_jump_pressed := 1.0

func _ready() -> void:
	_gravity = 2.0 * jump_height / (time_to_apex * time_to_apex)
	_jump_velocity = _gravity * time_to_apex
	floor_snap_length = 0.3
	floor_max_angle = deg_to_rad(46.0)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		look(event.relative * mouse_sensitivity)  # mouse motion is already per frame: no delta here

func look(amount: Vector2) -> void:
	rotate_y(-amount.x)
	head.rotation.x = clampf(head.rotation.x - amount.y, deg_to_rad(-89.0), deg_to_rad(89.0))

func _physics_process(delta: float) -> void:
	if InputMap.has_action("look_left"):
		look(Input.get_vector("look_left", "look_right", "look_up", "look_down") * stick_sensitivity * delta)
	_since_floor = 0.0 if is_on_floor() else _since_floor + delta
	_since_jump_pressed = 0.0 if Input.is_action_just_pressed("jump") else _since_jump_pressed + delta
	if not is_on_floor():
		velocity.y -= _gravity * (fall_gravity_scale if velocity.y < 0.0 else 1.0) * delta
	if _since_jump_pressed <= jump_buffer and _since_floor <= coyote_time:
		velocity.y = _jump_velocity
		_since_jump_pressed = jump_buffer + 1.0
		_since_floor = coyote_time + 1.0
	var input := Input.get_vector("move_left", "move_right", "move_forward", "move_back")
	var wish := global_basis * Vector3(input.x, 0.0, input.y)
	wish.y = 0.0
	wish = wish.normalized() * input.length() * (sprint_speed if Input.is_action_pressed("sprint") else walk_speed)
	var accel := acceleration if is_on_floor() else air_acceleration
	var horizontal := Vector3(velocity.x, 0.0, velocity.z).move_toward(wish, accel * delta)
	velocity.x = horizontal.x
	velocity.z = horizontal.z
	move_and_slide()
