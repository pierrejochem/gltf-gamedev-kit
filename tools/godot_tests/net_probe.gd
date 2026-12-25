extends Node
# Test helper: lets the client tell the server that it is done.
signal done
@rpc("any_peer", "call_remote", "reliable")
func finish() -> void:
	done.emit()
