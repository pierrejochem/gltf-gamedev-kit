class_name NetSession
extends Node
## Hosts or joins an ENet session. Add one to the scene tree (an autoload works well).
## Dedicated server: run the same project with `--headless` and call host().
signal peer_joined(id: int)
signal peer_left(id: int)
signal joined_server
signal join_failed

func host(port: int, max_clients := 8) -> Error:
	var peer := ENetMultiplayerPeer.new()
	var err := peer.create_server(port, max_clients)
	if err != OK:
		return err
	multiplayer.multiplayer_peer = peer
	multiplayer.peer_connected.connect(func(id: int) -> void: peer_joined.emit(id))
	multiplayer.peer_disconnected.connect(func(id: int) -> void: peer_left.emit(id))
	return OK

func join(address: String, port: int) -> Error:
	var peer := ENetMultiplayerPeer.new()
	var err := peer.create_client(address, port)
	if err != OK:
		return err
	multiplayer.multiplayer_peer = peer
	multiplayer.connected_to_server.connect(func() -> void: joined_server.emit())
	multiplayer.connection_failed.connect(func() -> void: join_failed.emit())
	return OK

func leave() -> void:
	if multiplayer.multiplayer_peer:
		multiplayer.multiplayer_peer.close()
	multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
