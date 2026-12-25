class_name LocomotionTree
## Builds an AnimationTree that blends idle, walk and run clips by speed, with the walk and run
## cycles kept in step. Works on the AnimationPlayer of an imported glTF character.
## Each frame: tree.set("parameters/blend_position", horizontal_speed)
static func build(player: AnimationPlayer, idle: StringName, walk: StringName, run: StringName,
		walk_speed: float, run_speed: float) -> AnimationTree:
	var space := AnimationNodeBlendSpace1D.new()
	space.min_space = 0.0
	space.max_space = run_speed
	space.sync = true
	for entry: Array in [[idle, 0.0], [walk, walk_speed], [run, run_speed]]:
		var clip := AnimationNodeAnimation.new()
		clip.animation = entry[0]
		space.add_blend_point(clip, entry[1])
		player.get_animation(entry[0]).loop_mode = Animation.LOOP_LINEAR
	var tree := AnimationTree.new()
	tree.tree_root = space
	player.get_parent().add_child(tree)
	tree.anim_player = tree.get_path_to(player)
	tree.active = true
	return tree
