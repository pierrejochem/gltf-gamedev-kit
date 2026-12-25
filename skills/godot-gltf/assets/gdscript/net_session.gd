class_name NetSession
extends Node
## Hosts or joins an ENet session. Add one to the scene tree (an autoload works well).
## Dedicated server: run the same project with `--headless` and call host().
signal peer_joined(id: int)
signal peer_left(id: int)
signal joined_server
signal join_failed
signal server_lost  # clients: stop sending input and return to the menu

func _ready() -> void:
	multiplayer.peer_connected.connect(func(id: int) -> void: peer_joined.emit(id))
	multiplayer.peer_disconnected.connect(func(id: int) -> void: peer_left.emit(id))
	multiplayer.connected_to_server.connect(func() -> void: joined_server.emit())
	multiplayer.connection_failed.connect(func() -> void: join_failed.emit())
	multiplayer.server_disconnected.connect(func() -> void: server_lost.emit())

func host(port: int, max_clients := 8) -> Error:
	var peer := ENetMultiplayerPeer.new()
	var err := peer.create_server(port, max_clients)
	if err == OK:
		multiplayer.multiplayer_peer = peer
	return err

func join(address: String, port: int) -> Error:
	var peer := ENetMultiplayerPeer.new()
	var err := peer.create_client(address, port)
	if err == OK:
		multiplayer.multiplayer_peer = peer
	return err

func leave() -> void:
	if multiplayer.multiplayer_peer:
		multiplayer.multiplayer_peer.close()
	multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
