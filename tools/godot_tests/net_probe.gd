extends Node
# Test helper: clients report results to the server.
signal done(peer: int, ok: bool)
@rpc("any_peer", "call_remote", "reliable")
func finish(ok: bool) -> void:
	done.emit(multiplayer.get_remote_sender_id(), ok)
