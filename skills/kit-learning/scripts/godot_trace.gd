extends SceneTree
# Records a running scene as a trace (version 1) for trace_check.py. Running a scene executes its code.
#   godot --headless --path PROJECT -s godot_trace.gd -- --scene res://x.tscn --seconds 5 --out /abs/trace.json
#   add --fixed-fps 60 to Godot's own options: one rendered frame per physics tick, so animations keep step
#   --ground Y   height of the lowest floor (default: the top of the lowest floor slab under the props,
#                which is warned about when it is not 0; else 0)
# Exit 0: written. 2: not written. Lines starting with TRACE_WARNING name what could not be recorded.
#
# Roles are node groups: kit_flying, kit_hanging, kit_door, kit_fire, kit_fuel, kit_character. Everything
# else visible is a resting prop. One prop = the nearest ancestor in a kit group; else a mesh with its own
# physics body (an imported "-col" mesh); else a physics body or instanced scene that holds no other prop;
# else each mesh on its own. An instanced scene larger than PROP_SIZE is split into its meshes.
# Ids are paths from the scene root. What cannot be recorded is left NOT TESTED, never assumed right.
# Optional metadata (all NodePaths are relative to the node that carries them):
#   any prop   kit_mount: NodePath to what carries or holds it (otherwise found from the geometry)
#   door       the node is the pivot, turning about its own vertical axis, and is closed when the scene
#              loads. Required: kit_limit: Vector2(low, high) degrees, signed like rotation_degrees.y. A method
#              kit_open() is called when recording starts; a door that does not swing is NOT TESTED.
#   fire       the node's position (plus a particle emission offset) is the flame's origin; a light is
#              searched among its children, then its siblings. kit_fuel: NodePath (else the nearest fuel)
#   character  the node's origin is the root. kit_feet: the two foot bone names (else found by name),
#              kit_sole: height of the foot bone above the sole (else from the rest pose and meshes),
#              kit_limits: {bone: Vector2(low, high)}, in degrees turned away from the rest pose

const GROUPS := ["kit_flying", "kit_hanging", "kit_door", "kit_fire", "kit_fuel", "kit_character"]
const TOUCH := 0.02
const PROP_SIZE := Vector3(3.0, 2.5, 3.0)  # nothing that is one piece of furniture is larger

var props := {}  # id: {node, role, meshes, box}
var doors := {}  # id: {node, closed, hinge, limit, samples, overlaps}
var flames: Array[Dictionary] = []
var characters: Array[Dictionary] = []
var closed_poses := {}  # door node: its transform as authored
var mounts := {}
var mesh_space := RID()  # the props' triangles, apart from the game's physics, for floors with no collider
var mesh_rids: Array[RID] = []
var ground := 0.0
var scene: Node
var deadline := 0

func _initialize() -> void:
	var args := _args()
	var seconds := float(args.get("seconds", "5"))
	deadline = Time.get_ticks_msec() + int(seconds * 5000) + 60000
	await process_frame
	var packed: PackedScene = load(args.scene) if args.has("scene") and ResourceLoader.exists(args.scene) else null
	if packed == null or not args.has("out") or seconds <= 0.0:
		printerr("usage: --scene res://x.tscn (an existing scene) --seconds N --out FILE [--ground Y]")
		return quit(2)
	scene = packed.instantiate()
	root.add_child(scene)
	current_scene = scene
	for node in scene.find_children("*", "Node3D", true, false):
		if node.is_in_group("kit_door"):
			closed_poses[node] = node.global_transform  # before any frame runs: closed
	await process_frame  # CSG shapes and the like only now have their geometry
	_collect()
	ground = float(args.ground) if args.has("ground") else _floor_height()
	for id in props:
		if props[id].role == "door" and props[id].meshes.is_empty():
			props[id].box.position.y = minf(props[id].box.position.y, ground)  # nothing known to hold up
	mounts = _mounts()  # now, while everything is where it was authored and nothing has been freed
	if characters.any(func(c: Dictionary) -> bool: return c.node != null):
		_build_mesh_space()
	for i in 2:
		await physics_frame  # physics bodies are now known to the space
	for id in doors:
		_sweep(id)
	for id in doors:
		if doors[id].node.has_method("kit_open"):
			doors[id].node.kit_open()
	var rate := Engine.physics_ticks_per_second
	var every := maxi(1, floori(rate / 60.0))
	var frames: Array[Dictionary] = []
	for tick in int(seconds * rate) + 1:
		if tick > 0:
			await physics_frame
		if tick % every == 0:
			_sample(float(tick) / rate, frames)
	_write(args, frames)

func _process(_delta: float) -> bool:
	if deadline > 0 and Time.get_ticks_msec() > deadline:  # a script error stops the recording, not Godot
		printerr("TRACE_ERROR timed out")
		quit(2)
	return false

func _args() -> Dictionary:
	var d := {}
	var raw := OS.get_cmdline_user_args()
	for i in range(0, raw.size() - 1):
		if raw[i].begins_with("--"):
			d[raw[i].substr(2)] = raw[i + 1]
	return d

func _warn(text: String) -> void:
	print("TRACE_WARNING ", text)

func _id(node: Node) -> String:
	return str(scene.get_path_to(node))

# --- what is in the scene ---

func _group(node: Node) -> String:
	for group in GROUPS:
		if node.is_in_group(group):
			return group
	return ""

func _is_mesh(node: Node) -> bool:
	if node is CSGShape3D:
		return node.is_root_shape() and node.is_visible_in_tree()
	return (node is MeshInstance3D or node is MultiMeshInstance3D) and node.is_visible_in_tree()

func _has_mesh(node: Node) -> bool:
	return _is_mesh(node) or node.find_children("*", "Node", true, false).any(_is_mesh)

func _holds_others(node: Node) -> bool:
	return node.find_children("*", "Node", true, false).any(func(n: Node) -> bool:
		return _group(n) != "" or ((n is PhysicsBody3D or n.scene_file_path != "") and _has_mesh(n)))

# The node that stands for the prop a mesh belongs to, or null for a mesh of a character.
func _owner_of(mesh: Node) -> Node:
	var node := mesh
	while node != scene:
		if _group(node) != "":
			return null if _group(node) == "kit_character" else node
		node = node.get_parent()
	if mesh.get_children().any(func(n: Node) -> bool: return n is PhysicsBody3D):
		return mesh
	node = mesh
	while node != scene:
		if (node is PhysicsBody3D or node.scene_file_path != "") and not _holds_others(node):
			return node
		node = node.get_parent()
	return mesh

# The box around the meshes, each moved by "shift" from where it is now.
func _box(meshes: Array, shift := Transform3D()) -> AABB:
	var box: AABB = (shift * meshes[0].global_transform) * meshes[0].get_aabb()
	for mesh in meshes.slice(1):
		box = box.merge((shift * mesh.global_transform) * mesh.get_aabb())
	return box

# From a door's pose now back to its closed pose.
func _closing(node: Node3D) -> Transform3D:
	return closed_poses.get(node, node.global_transform) * node.global_transform.affine_inverse()

func _has_collider(node: Node) -> bool:
	return ([node] + node.find_children("*", "Node", true, false)).any(func(n: Node) -> bool:
		return n is CollisionObject3D or (n is CSGShape3D and n.use_collision))

# A room that came in as one scene or body must not become one box that "holds" whatever is inside it.
func _split_large(owned: Dictionary) -> void:
	for node in owned.keys():
		var meshes: Array = owned[node]
		if _group(node) != "" or meshes.size() < 2:
			continue
		var size := _box(meshes).size
		if size.x <= PROP_SIZE.x and size.y <= PROP_SIZE.y and size.z <= PROP_SIZE.z:
			if node.scene_file_path != "" and not _has_collider(node):
				_warn("%s: %d meshes with no collider are one prop; what floats inside it may be missed" % [_id(node), meshes.size()])
			continue
		if node.scene_file_path == "":
			_warn("%s: %d meshes in a box of %s m are one prop; what floats inside it may be missed" % [_id(node), meshes.size(), size])
			continue
		_warn("%s is too large to be one prop: its meshes are separate props" % _id(node))
		owned.erase(node)
		for mesh in meshes:
			owned.get_or_add(mesh, []).append(mesh)

func _collect() -> void:
	var nodes := scene.find_children("*", "Node", true, false)
	var owned := {}  # prop node: its meshes
	var people: Array[Node] = []
	for node in nodes:
		var group := _group(node)
		if group == "kit_character":
			people.append(node)
		elif group != "" and node is Node3D:
			owned.get_or_add(node, [])
		if _is_mesh(node):
			var prop := _owner_of(node)
			if prop != null:
				owned.get_or_add(prop, []).append(node)
	_split_large(owned)
	if not nodes.any(func(n: Node) -> bool: return _group(n) != ""):
		_warn("no kit_ groups in this scene: things that hang will read as floating, and doors, fire and motion are not tested")
	for node in owned:
		var meshes: Array = owned[node]
		var group := _group(node)
		if meshes.is_empty() and group != "kit_fire":
			_warn("%s is in %s but has no visible mesh of its own: not tested" % [_id(node), group])
			if group != "kit_door":
				continue  # a door stays as a prop without a swing, so that doors cannot PASS
		var role := group.trim_prefix("kit_") if group != "" else "resting"
		var box := _box(meshes, _closing(node) if role == "door" else Transform3D()) if not meshes.is_empty() else AABB(node.global_position, Vector3.ZERO)
		props[_id(node)] = {"node": node, "role": role, "meshes": meshes, "box": box}
	for id in props:
		match props[id].role:
			"door":
				if not props[id].meshes.is_empty():
					_add_door(id)
			"fire":
				_add_flame(id)
	for node in people:
		_add_character(node)

# --- doors ---

func _add_door(id: String) -> void:
	var node: Node3D = props[id].node
	if not node.has_meta("kit_limit"):
		_warn("%s has no kit_limit: this door is not tested" % id)
		return
	var closed: Transform3D = closed_poses.get(node, node.global_transform)
	doors[id] = {"node": node, "closed": closed, "hinge": closed.origin, "limit": node.get_meta("kit_limit"),
			"samples": [], "overlaps": [], "moved": 0.0}

# Turn of the door about the world's vertical axis since it was closed, in -180 to 180.
func _turn(door: Dictionary) -> float:
	var basis: Basis = door.node.global_transform.basis.orthonormalized() * door.closed.basis.orthonormalized().inverse()
	var x := basis * Vector3.RIGHT
	return rad_to_deg(atan2(-x.z, x.x))

# Rotates the leaf's box through the limits and asks the physics space what it would pass through.
# Only collision shapes are found. Rigid bodies and characters are pushed by a door, not walls.
func _sweep(id: String) -> void:
	var door: Dictionary = doors[id]
	var closed: Transform3D = door.closed
	var basis := closed.basis.orthonormalized()
	var to_leaf := Transform3D(basis, closed.origin).affine_inverse()  # keeps the scale in the box
	var box := _box(props[id].meshes, to_leaf * _closing(door.node))
	var low := box.position + Vector3.ONE * TOUCH  # shrunk, so that touching is not overlapping
	var high := box.end - Vector3.ONE * TOUCH
	var long := 0 if box.size.x >= box.size.z else 2
	var clear := box.size[2 - long] / 2.0 + TOUCH  # a real hinge lets the leaf's edge turn past the jamb
	if absf(box.position[long]) <= 0.05:
		low[long] = maxf(low[long], clear)
	if absf(box.end[long]) <= 0.05:
		high[long] = minf(high[long], -clear)
	var shape := BoxShape3D.new()
	shape.size = (high - low).maxf(0.005)
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = shape
	query.margin = 0.0
	var skip: Array[RID] = []
	for body in scene.find_children("*", "CollisionObject3D", true, false):
		if door.node == body or door.node.is_ancestor_of(body) or body is RigidBody3D or body is CharacterBody3D or _in_character(body):
			skip.append(body.get_rid())
	query.exclude = skip
	var range_: Vector2 = door.limit
	var hits := {}  # with: angle
	var space: PhysicsDirectSpaceState3D = door.node.get_world_3d().direct_space_state
	for step in ceili(range_.y - range_.x) + 1:
		var deg := minf(range_.x + step, range_.y)
		query.transform = Transform3D(Basis(Vector3.UP, deg_to_rad(deg)) * basis, closed.origin) * Transform3D(Basis(), (low + high) / 2.0)
		for hit in space.intersect_shape(query):
			var other := _hit_id(hit.collider)
			if not hits.has(other) or absf(deg) < absf(hits[other]):
				hits[other] = deg
	for other in hits:
		door.overlaps.append({"deg": hits[other], "with": other})

func _hit_id(collider: Node) -> String:
	var node := collider
	while node != null and node != scene:
		if props.has(_id(node)):
			return _id(node)
		node = node.get_parent()
	return _id(collider)

func _in_character(node: Node) -> bool:
	while node != null:
		if node.is_in_group("kit_character"):
			return true
		node = node.get_parent()
	return false

# --- mounts ---

func _meta_mount(id: String) -> String:
	var node: Node = props[id].node
	if not node.has_meta("kit_mount"):
		return ""
	var target := node.get_node_or_null(node.get_meta("kit_mount"))
	if target == null or not props.has(_id(target)):
		_warn("%s: kit_mount does not name a prop" % id)
		return ""
	return _id(target)

func _gap(a: AABB, b: AABB) -> float:
	return (b.position - a.end).max(a.position - b.end).max(Vector3.ZERO).length()

func _over(a: AABB, b: AABB) -> bool:
	return a.position.x < b.end.x and b.position.x < a.end.x and a.position.z < b.end.z and b.position.z < a.end.z

# The prop's triangles in the world, three corners each.
func _faces(prop: Dictionary) -> PackedVector3Array:
	if not prop.has("faces"):
		var faces := PackedVector3Array()
		for mesh in prop.meshes:
			var shape: Mesh = null
			if mesh is MeshInstance3D:
				shape = mesh.mesh
			elif mesh is CSGShape3D and not mesh.get_meshes().is_empty():
				shape = mesh.get_meshes()[1]
			if shape != null:
				faces.append_array(mesh.global_transform * shape.get_faces())
		prop["faces"] = faces
	return prop.faces

# True when the carrier's triangles, not just its box, are under the prop: no lower than its underside
# and no higher than "highest".
func _carries(carrier: Dictionary, box: AABB, highest: float) -> bool:
	var faces := _faces(carrier)
	for at in [Vector2(0.5, 0.5), Vector2(0.1, 0.1), Vector2(0.9, 0.1), Vector2(0.1, 0.9), Vector2(0.9, 0.9)]:
		var from := Vector3(box.position.x + box.size.x * at.x, highest, box.position.z + box.size.z * at.y)
		for i in range(0, faces.size(), 3):
			var hit: Variant = Geometry3D.ray_intersects_triangle(from, Vector3.DOWN, faces[i], faces[i + 1], faces[i + 2])
			if hit != null and hit.y >= box.position.y - TOUCH - 0.001:
				return true
	return false

func _mounts() -> Dictionary:
	var found_mounts := {}
	var hanging: Array[String] = []
	for id in props:
		var meta := _meta_mount(id)
		if meta != "":
			found_mounts[id] = meta
			continue
		var box: AABB = props[id].box
		if props[id].role == "hanging":
			hanging.append(id)
		elif props[id].role in ["resting", "fuel"]:
			var others := props.keys().filter(func(o: String) -> bool:
				return o != id and props[o].role not in ["flying", "fire"] and _over(box, props[o].box))
			if others.any(func(o: String) -> bool: return absf(box.position.y - props[o].box.end.y) <= TOUCH):
				continue  # it stands on top of something
			others.sort_custom(func(x: String, y: String) -> bool: return props[x].box.position.y < props[y].box.position.y)
			for o in others:
				var carrier: AABB = props[o].box
				var under := box.position.y
				if under < carrier.position.y - TOUCH or under > carrier.end.y + TOUCH:
					continue
				# standing on a surface inside the carrier (a shelf), or sunk into it from above by less than half
				if (_carries(props[o], box, under + TOUCH)
						or (carrier.position.y < under and _carries(props[o], box, box.get_center().y))):
					found_mounts[id] = o
					break
	# hang from what is fixed first, then from what already hangs: no two hold only each other
	var solid := props.keys().filter(func(o: String) -> bool: return props[o].role not in ["hanging", "flying", "fire"])
	var found := true
	while found:
		found = false
		for id in hanging:
			if found_mounts.has(id):
				continue
			for o in solid:
				if _gap(props[id].box, props[o].box) <= TOUCH:
					found_mounts[id] = o
					solid.append(id)
					found = true
					break
	return found_mounts

# --- fire ---

func _add_flame(id: String) -> void:
	var node: Node3D = props[id].node
	var emitters := [node] + node.find_children("*", "GPUParticles3D", true, false)
	var origin := node.global_position
	for emitter in emitters:
		if emitter is GPUParticles3D and emitter.process_material is ParticleProcessMaterial:
			origin = emitter.global_transform * emitter.process_material.emission_shape_offset
			break
	var fuel := ""
	if node.has_meta("kit_fuel"):
		var target := node.get_node_or_null(node.get_meta("kit_fuel"))
		if target != null and props.has(_id(target)) and props[_id(target)].role == "fuel":
			fuel = _id(target)
	else:
		var near := INF
		for o in props:
			var distance := _gap(props[o].box, AABB(origin, Vector3.ZERO))
			if props[o].role == "fuel" and distance < near:
				near = distance
				fuel = o
	if fuel == "":
		_warn("%s: no fuel found (group kit_fuel), so this flame is not tested" % id)
		return
	var flame := {"id": id, "origin": _array(origin), "fuel": fuel}
	var lights := node.find_children("*", "Light3D", true, false)
	if lights.is_empty():
		lights = node.get_parent().find_children("*", "Light3D", false, false)
	for light in lights:
		if light is OmniLight3D or light is SpotLight3D:
			flame["light"] = _array(light.global_position)
			break
	flames.append(flame)

# --- characters ---

func _add_character(node: Node) -> void:
	var id := _id(node)
	var skeletons := node.find_children("*", "Skeleton3D", true, false)
	if not node is Node3D or skeletons.is_empty():
		_warn("%s has no Skeleton3D: not recorded" % id)
		return _drop_character(id)
	var skeleton: Skeleton3D = skeletons[0]
	var feet: Array = Array(node.get_meta("kit_feet", []))
	if feet.is_empty():
		var pattern := RegEx.create_from_string("(?i)(left.*foot|right.*foot|foot[._ ]?[lr]$|^[lr][._ ]foot)")
		for bone in skeleton.get_bone_count():
			if pattern.search(skeleton.get_bone_name(bone)):
				feet.append(skeleton.get_bone_name(bone))
	if feet.size() != 2 or feet.any(func(n: String) -> bool: return skeleton.find_bone(n) < 0):
		_warn("%s: need exactly 2 foot bones, got %s (set kit_feet): not recorded" % [id, feet])
		return _drop_character(id)
	var bottom := INF
	for mesh in node.find_children("*", "MeshInstance3D", true, false):
		if _is_mesh(mesh):
			bottom = minf(bottom, (mesh.global_transform * mesh.get_aabb()).position.y)
	if bottom == INF:
		bottom = node.global_position.y
	var soles := []
	for foot in feet:
		var rest := skeleton.global_transform * skeleton.get_bone_global_rest(skeleton.find_bone(foot))
		soles.append(node.get_meta("kit_sole", rest.origin.y - bottom))
	var bodies: Array[RID] = []
	for body in [node] + node.find_children("*", "CollisionObject3D", true, false):
		if body is CollisionObject3D:
			bodies.append(body.get_rid())
	var character := {"id": id, "node": node, "skeleton": skeleton, "feet": feet, "soles": soles,
			"limits": node.get_meta("kit_limits", {}), "bodies": bodies, "poses": [], "frames": []}
	# IK and other skeleton modifiers are only visible while this signal is handled
	skeleton.skeleton_updated.connect(func() -> void: character.poses = _poses(skeleton))
	characters.append(character)

# Listed without frames, so that motion cannot PASS while this character was never looked at.
func _drop_character(id: String) -> void:
	characters.append({"id": id, "node": null, "feet": ["left_foot", "right_foot"], "limits": {}, "frames": []})

func _poses(skeleton: Skeleton3D) -> Array:
	return range(skeleton.get_bone_count()).map(func(bone: int) -> Transform3D: return skeleton.get_bone_global_pose(bone))

func _build_mesh_space() -> void:
	mesh_space = PhysicsServer3D.space_create()
	PhysicsServer3D.space_set_active(mesh_space, true)
	mesh_rids.append(mesh_space)
	for id in props:
		var faces := _faces(props[id])
		if props[id].role in ["flying", "fire"] or faces.is_empty():
			continue
		var shape := PhysicsServer3D.concave_polygon_shape_create()
		PhysicsServer3D.shape_set_data(shape, {"faces": faces, "backface_collision": true})
		var body := PhysicsServer3D.body_create()
		PhysicsServer3D.body_set_mode(body, PhysicsServer3D.BODY_MODE_STATIC)
		PhysicsServer3D.body_add_shape(body, shape)
		PhysicsServer3D.body_set_space(body, mesh_space)
		mesh_rids.append_array([body, shape])

func _lying(node: Node3D, skeleton: Skeleton3D) -> bool:
	if node.global_transform.basis.y.normalized().y < 0.7:
		return true
	return skeleton.find_children("*", "PhysicalBone3D", true, false).any(func(b: Node) -> bool: return b.is_simulating_physics())

func _sample_character(c: Dictionary, t: float) -> void:
	if not is_instance_valid(c.node) or not is_instance_valid(c.skeleton) or _lying(c.node, c.skeleton):
		return
	var skeleton: Skeleton3D = c.skeleton
	var poses: Array = c.poses if not c.poses.is_empty() else _poses(skeleton)
	var joints := {}
	for bone in skeleton.get_bone_count():
		joints[skeleton.get_bone_name(bone)] = skeleton.global_transform * (poses[bone] as Transform3D).origin
	var under := []
	var space: PhysicsDirectSpaceState3D = c.node.get_world_3d().direct_space_state
	for i in 2:
		var sole: Vector3 = joints[c.feet[i]] - Vector3(0, c.soles[i], 0)
		joints[c.feet[i]] = sole
		var query := PhysicsRayQueryParameters3D.create(sole + Vector3(0, 0.5, 0), sole - Vector3(0, 3, 0), 0xFFFFFFFF, c.bodies)
		var hit := space.intersect_ray(query)
		if not hit:  # no collider: the floor may be only a mesh, however far down
			hit = PhysicsServer3D.space_get_direct_state(mesh_space).intersect_ray(
					PhysicsRayQueryParameters3D.create(sole + Vector3(0, 0.5, 0), sole - Vector3(0, 10000, 0)))
			if not hit:
				_warn("nothing is under %s's feet: its motion is not tested" % c.id)
				c.node = null  # an unknown floor cannot show that it does not float
				c.frames.clear()
				return
			if not c.has("meshes_only"):
				c["meshes_only"] = true
				_warn("no collider under %s: the floor height there is taken from the meshes" % c.id)
		under.append(hit.position.y)
	for name_ in joints:
		joints[name_] = _array(joints[name_])
	var angles := {}
	for joint in c.limits:
		var bone := skeleton.find_bone(joint)
		if bone >= 0:
			var rest := skeleton.get_bone_rest(bone).basis.get_rotation_quaternion()
			var parent := skeleton.get_bone_parent(bone)
			var local: Transform3D = poses[bone] if parent < 0 else (poses[parent] as Transform3D).affine_inverse() * (poses[bone] as Transform3D)
			angles[joint] = rad_to_deg(rest.angle_to(local.basis.get_rotation_quaternion()))
	c.frames.append({"t": t, "root": _array(c.node.global_position), "joints": joints, "angles": angles, "ground": under})

# --- recording ---

func _array(v: Vector3) -> Array:
	return [v.x, v.y, v.z]

# The top of the lowest floor slab: a flat resting prop that covers at least half the ground the resting
# props take up, with most of them above it (which a ceiling does not have). Else 0.
func _floor_height() -> float:
	var resting := props.values().filter(func(p: Dictionary) -> bool: return p.role == "resting")
	if resting.is_empty():
		return 0.0
	var whole: AABB = resting[0].box
	for p in resting:
		whole = whole.merge(p.box)
	var needed := maxf(4.0, whole.size.x * whole.size.z / 2.0)
	var height := INF
	var from := ""
	for id in props:
		var box: AABB = props[id].box
		if props[id].role != "resting" or box.size.y > 0.6 or box.size.x * box.size.z < needed or box.end.y >= height:
			continue
		var above := resting.filter(func(p: Dictionary) -> bool: return p.box.get_center().y > box.end.y).size()
		var below := resting.filter(func(p: Dictionary) -> bool: return p.box.get_center().y < box.position.y).size()
		if above > below:
			height = box.end.y
			from = id
	if height == INF or absf(height) <= TOUCH:
		return 0.0
	_warn("the floor taken to be at %.3f m, the top of %s (pass --ground if that is wrong)" % [height, from])
	return height

func _sample(t: float, frames: Array[Dictionary]) -> void:
	var centres := {}
	for id in props:
		var p: Dictionary = props[id]
		if p.role in ["resting", "hanging", "fuel"] and is_instance_valid(p.node) and p.meshes.all(is_instance_valid):
			centres[id] = _array(_box(p.meshes).get_center())
	frames.append({"t": t, "props": centres})
	for id in doors:
		var door: Dictionary = doors[id]
		if not is_instance_valid(door.node):
			continue
		var deg := _turn(door)
		if not door.samples.is_empty():
			var last: float = door.samples[-1].deg
			deg = last + wrapf(deg - last, -180.0, 180.0)
		door.samples.append({"t": t, "deg": deg})
		door.moved = maxf(door.moved, door.node.global_position.distance_to(door.closed.origin))
	for c in characters:
		if c.node != null:
			_sample_character(c, t)

func _write(args: Dictionary, frames: Array[Dictionary]) -> void:
	var trace := {"version": 1, "ground": ground, "props": [], "frames": frames, "doors": [], "flames": flames, "characters": []}
	for id in props:
		var box: AABB = props[id].box
		var prop := {"id": id, "role": props[id].role, "min": _array(box.position), "max": _array(box.end)}
		if mounts.has(id):
			prop["mount"] = mounts[id]
		trace.props.append(prop)
	for id in doors:
		var door: Dictionary = doors[id]
		var lowest := 0.0
		var highest := 0.0
		for s in door.samples:
			lowest = minf(lowest, s.deg)
			highest = maxf(highest, s.deg)
		if door.moved > TOUCH and highest - lowest < 0.5:
			continue  # a sliding door
		var limit: Vector2 = door.limit
		trace.doors.append({"id": id, "hinge": _array(door.hinge), "limit": [limit.x, limit.y],
				"samples": door.samples, "overlaps": door.overlaps})
	for c in characters:
		var limits := {}
		for joint in c.limits:
			limits[joint] = [c.limits[joint].x, c.limits[joint].y]
		trace.characters.append({"id": c.id, "feet": c.feet, "limits": limits, "frames": c.frames})
	mesh_rids.reverse()  # bodies and shapes before their space
	for rid in mesh_rids:
		PhysicsServer3D.free_rid(rid)
	var file := FileAccess.open(args.out, FileAccess.WRITE)
	if file == null:
		printerr("cannot write %s: %s" % [args.out, error_string(FileAccess.get_open_error())])
		return quit(2)
	file.store_string(JSON.stringify(trace))
	file.close()
	print("TRACE_WRITTEN ", args.out)
	quit(0)
