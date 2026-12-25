extends SceneTree
# Two-process test of net_session.gd and net_player.gd. Arguments after --: server|client PORT
func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var is_server := args[0] == "server"
	var port := int(args[1])
	await process_frame
	var session := NetSession.new()
	session.name = "Net"
	root.add_child(session)
	var player := NetPlayer.new()
	player.name = "Player"
	root.add_child(player)
	var probe: Node = load("res://net_probe.gd").new()
	probe.name = "Probe"
	root.add_child(probe)
	var state := {"done": false, "joined": false}
	if is_server:
		session.peer_joined.connect(func(id: int) -> void: player.owner_id = id)
		probe.done.connect(func() -> void: state.done = true)
		if session.host(port) != OK:
			print("NET_SERVER FAIL cannot host")
			quit(1)
			return
		print("NET_SERVER READY")
		for i in 1800:
			await physics_frame
			if state.done:
				break
		# 120 honest inputs (10 m), then 300 inputs flooded in one second: only about 60 + the banked 30 may pass
		var flood_moved := (-10.0 - player.position.z) * 12.0  # inputs accepted during the flood
		var ok: bool = state.done and flood_moved > 55.0 and flood_moved < 95.0 and player.rejected == 0
		print("NET_SERVER ", "PASS" if ok else "FAIL", " z=%.3f flood_inputs_accepted=%.0f of 300" % [player.position.z, flood_moved])
		quit(0 if ok else 1)
	else:
		session.joined_server.connect(func() -> void: state.joined = true)
		session.join("127.0.0.1", port)
		for i in 600:
			await physics_frame
			if state.joined:
				break
		if not state.joined:
			print("NET_CLIENT FAIL could not join")
			quit(1)
			return
		player.owner_id = root.multiplayer.get_unique_id()
		for i in 10:
			await physics_frame
		var worst := 0
		for i in 120:
			player.local_input(Vector2(0, -3))  # oversized on purpose: both sides clamp it to length 1
			worst = maxi(worst, player.unacknowledged())
			await physics_frame
		var predicted := player.position.z
		for i in 60:  # standing still: a client still sends an input every tick, so acknowledgements keep flowing
			player.local_input(Vector2.ZERO)
			await physics_frame
		var ok := absf(predicted + 10.0) < 0.01 and absf(player.position.z + 10.0) < 0.01 and player.unacknowledged() < 30
		print("NET_CLIENT ", "PASS" if ok else "FAIL", " predicted=%.3f settled=%.3f worst_unacked=%d" % [predicted, player.position.z, worst])
		for i in 60:  # a cheating client sends five inputs per tick
			for j in 5:
				player.local_input(Vector2(0, -1))
			await physics_frame
		for i in 30:
			await physics_frame
		root.get_node("Probe").finish.rpc_id(1)
		for i in 30:
			await physics_frame
		quit(0 if ok else 1)
