extends Node3D
# Root script of the scenes the trace recorder is tested on (tools/test_godot.py writes one .tscn per variant).
# faulty: a floating crate, a door pivoting at its centre, flames beside their log.  fixed: none of these.
# fixed:  its walker is posed by a skeleton modifier, as IK would.
# extra:  a lamp off its ceiling, a book in mid-air in a bookcase, a block in the door's way, sliding feet,
#         a floating CSG box.
# gaps:   a door without a limit, a character without a skeleton; a bookcase and a walker are freed midway.
# nocollider: the floor is only a mesh, and one door has no mesh at all.
# hover:  the floor is only a mesh, and the walker walks 1 m above it.  void: nothing at all is under the walker.
@export var variant := "fixed"

class Door extends Node3D:
	var time := -1.0
	func kit_open() -> void:
		time = 0.0
	func _physics_process(delta: float) -> void:
		if time >= 0.0:
			time += delta
			rotation.y = deg_to_rad(-90.0) * smoothstep(0.0, 1.0, time / 1.5)

class Gait extends SkeletonModifier3D:
	var walker: Node
	func _process_modification() -> void:
		walker.step()

class Walker extends CharacterBody3D:
	const SPEED := 0.8
	const PERIOD := 1.0
	var sliding := false
	var time := 0.0
	var modified := false  # pose the feet from a skeleton modifier, as IK does
	var skeleton: Skeleton3D
	func _physics_process(delta: float) -> void:
		time += delta
		position.z += SPEED * delta
		if not modified and not sliding:
			step()
	func step() -> void:
		var stride := SPEED * PERIOD / 2.0
		for side in 2:
			var phase := fposmod(time / PERIOD + side * 0.5, 1.0)
			var z := stride / 2.0 - SPEED * phase * PERIOD  # on the ground: still in the world
			var lift := 0.0
			if phase >= 0.5:
				var u := (phase - 0.5) * 2.0
				z = -stride / 2.0 + stride * smoothstep(0.0, 1.0, u)
				lift = 0.1 * sin(PI * u)
			skeleton.set_bone_pose_position(side + 1, Vector3(-0.1 + 0.2 * side, 0.08 + lift - 0.9, z))

func _ready() -> void:
	var faulty := variant == "faulty"
	var extra := variant == "extra"
	if variant in ["nocollider", "hover"]:
		_part(self, "Floor", Vector3(12, 0.2, 12), Vector3(0, -0.1, 0))
	else:
		_solid("Floor", Vector3(12, 0.2, 12), Vector3(0, -0.1, 0))
	_solid("WallLeft", Vector3(1.05, 3, 0.2), Vector3(-0.975, 1.5, -3.1))
	_solid("WallRight", Vector3(1.05, 3, 0.2), Vector3(0.975, 1.5, -3.1))
	_solid("Ceiling", Vector3(3, 0.1, 0.6), Vector3(0, 3.05, -3.1))
	_solid("Crate", Vector3(0.5, 0.5, 0.5), Vector3(2, 1.25 if faulty else 0.25, -1.5))

	var lamp := _part(self, "Lamp", Vector3(0.2, 0.4, 0.2), Vector3(0, 2.4 if extra else 2.8, -3.1))  # under the ceiling, clear of the walls
	lamp.add_to_group("kit_hanging")

	# a bookcase as one mesh-only prop, with a book inside its box, on the middle board
	var surface := SurfaceTool.new()
	for part in [[Vector3(0.05, 1.5, 0.3), Vector3(-0.425, 0.75, 0)], [Vector3(0.05, 1.5, 0.3), Vector3(0.425, 0.75, 0)],
			[Vector3(0.8, 0.05, 0.3), Vector3(0, 0.775, 0)]]:
		var box := BoxMesh.new()
		box.size = part[0]
		surface.append_from(box, 0, Transform3D(Basis(), part[1]))
	var bookcase := MeshInstance3D.new()
	bookcase.name = "Bookcase"
	bookcase.mesh = surface.commit()
	bookcase.position = Vector3(3.5, 0, 0)
	add_child(bookcase)
	_part(self, "Book", Vector3(0.15, 0.2, 0.1), Vector3(3.5, 1.2 if extra else 0.9, 0))

	var door := Door.new()
	door.name = "Door"
	door.position = Vector3(0.0 if faulty else -0.45, 0, -3.03)
	if variant != "gaps":
		door.set_meta("kit_limit", Vector2(-90, 0))
	door.add_to_group("kit_door")
	var leaf := Vector3(0.0 if faulty else 0.45, 1.055, 0)
	_part(door, "Leaf", Vector3(0.9, 2.1, 0.06), leaf)
	_body(door, "Body", Vector3(0.9, 2.1, 0.06), leaf, AnimatableBody3D.new())
	add_child(door)
	if extra:
		_solid("Block", Vector3(0.3, 0.5, 0.3), Vector3(0.05, 0.25, -2.5))

	var log_node := Node3D.new()
	log_node.name = "Log"
	log_node.position = Vector3(-3.5, 0, 0)
	log_node.add_to_group("kit_fuel")
	add_child(log_node)
	_part(log_node, "Mesh", Vector3(0.5, 0.15, 0.15), Vector3(0, 0.075, 0))
	var flame := GPUParticles3D.new()
	flame.name = "Flame"
	flame.position = Vector3(-3.5, 0.15, 0)
	var material := ParticleProcessMaterial.new()
	material.emission_shape_offset = Vector3(0.6 if faulty else 0.0, 0, 0)  # the node is right, the particles are not
	flame.process_material = material
	flame.add_to_group("kit_fire")
	var light := OmniLight3D.new()
	light.position.x = material.emission_shape_offset.x / 2.0
	light.position.y = 0.2
	flame.add_child(light)
	add_child(flame)

	_walker(extra, variant == "fixed")
	if variant == "hover":
		$Walker.position.y = 1.0
	if variant == "void":
		$Walker.position.x = -20.0  # beyond the edge of the floor

	if variant == "fixed":  # a CSG shelf unit with a book inside its box
		var shelf := CSGCombiner3D.new()
		shelf.name = "CsgShelf"
		shelf.position = Vector3(4.5, 0, -2)
		for part in [[Vector3(0.05, 1.5, 0.3), Vector3(-0.425, 0.75, 0)], [Vector3(0.8, 0.05, 0.3), Vector3(0, 0.775, 0)]]:
			var csg := CSGBox3D.new()
			csg.size = part[0]
			csg.position = part[1]
			shelf.add_child(csg)
		add_child(shelf)
		_part(self, "Novel", Vector3(0.15, 0.2, 0.1), Vector3(4.5, 0.9, -2))
	if extra:
		var blob := CSGBox3D.new()
		blob.name = "Blob"
		blob.size = Vector3(0.5, 0.5, 0.5)
		blob.position = Vector3(2, 1.25, 1.5)
		add_child(blob)
	if variant == "gaps":
		var ghost := Node3D.new()
		ghost.name = "Ghost"
		ghost.add_to_group("kit_character")
		add_child(ghost)
		get_tree().create_timer(0.5, true, true).timeout.connect(func() -> void:
			$Bookcase.queue_free()
			$Walker.queue_free())
	if variant == "nocollider":
		var hatch := Node3D.new()
		hatch.name = "Hatch"
		hatch.position = Vector3(4, 1, 1)
		hatch.set_meta("kit_limit", Vector2(0, 90))
		hatch.add_to_group("kit_door")
		add_child(hatch)

func _walker(sliding: bool, modified: bool) -> void:
	var walker := Walker.new()
	walker.name = "Walker"
	walker.sliding = sliding
	walker.modified = modified
	walker.position = Vector3(-2, 0, -2)
	walker.add_to_group("kit_character")
	walker.set_meta("kit_limits", {"hips": Vector2(0, 5)})
	var capsule := CollisionShape3D.new()
	capsule.shape = CapsuleShape3D.new()
	capsule.shape.height = 1.7
	capsule.position.y = 0.85
	walker.add_child(capsule)
	var skeleton := Skeleton3D.new()
	walker.skeleton = skeleton
	for bone in [["hips", -1, Vector3(0, 0.9, 0)], ["left_foot", 0, Vector3(-0.1, -0.82, 0)], ["right_foot", 0, Vector3(0.1, -0.82, 0)]]:
		var index := skeleton.add_bone(bone[0])
		skeleton.set_bone_parent(index, bone[1])
		skeleton.set_bone_rest(index, Transform3D(Basis(), bone[2]))
	skeleton.reset_bone_poses()
	walker.add_child(skeleton)
	_part(skeleton, "Skin", Vector3(0.4, 1.7, 0.3), Vector3(0, 0.85, 0))
	if modified:
		var gait := Gait.new()
		gait.walker = walker
		skeleton.add_child(gait)
	add_child(walker)

func _part(parent: Node, part_name: String, size: Vector3, at: Vector3) -> MeshInstance3D:
	var mesh := MeshInstance3D.new()
	mesh.name = part_name
	mesh.mesh = BoxMesh.new()
	mesh.mesh.size = size
	mesh.position = at
	parent.add_child(mesh)
	return mesh

func _body(parent: Node, body_name: String, size: Vector3, at: Vector3, body: PhysicsBody3D) -> PhysicsBody3D:
	body.name = body_name
	body.position = at
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	shape.shape.size = size
	body.add_child(shape)
	parent.add_child(body)
	return body

func _solid(solid_name: String, size: Vector3, at: Vector3) -> void:
	var body := _body(self, solid_name, size, at, StaticBody3D.new())
	_part(body, "Mesh", size, Vector3.ZERO)
