class_name Hitscan
## Instant-hit weapon ray. Call from _physics_process. Returns {} on a miss, else a dictionary with
## position, normal, collider and more.
static func fire(muzzle: Node3D, max_range: float, mask: int, exclude: Array[RID] = []) -> Dictionary:
	var origin := muzzle.global_position
	var target := origin - muzzle.global_basis.z * max_range  # -Z is forward
	var query := PhysicsRayQueryParameters3D.create(origin, target, mask, exclude)
	query.collide_with_areas = false
	return muzzle.get_world_3d().direct_space_state.intersect_ray(query)
