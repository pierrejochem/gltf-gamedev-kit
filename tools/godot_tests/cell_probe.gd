extends Node3D
# A test cell that remembers whether its chest was opened.
var opened := false

func get_state() -> Dictionary:
	return {"opened": opened}

func set_state(state: Dictionary) -> void:
	opened = state.get("opened", false)
