extends SceneTree
# Multi-process test of net_session.gd, net_spawner.gd and net_player.gd.
# Arguments after --: server|host|mover|observer PORT
#   server    dedicated server            host      server that also owns a player
#   mover     client that moves and then floods inputs
#   observer  client that only watches the mover
var session: NetSession
var spawner: NetSpawner
var probe: Node

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var role := args[0]
	var port := int(args[1])
	await process_frame
	session = NetSession.new()
	session.name = "Net"
	root.add_child(session)
	spawner = NetSpawner.new()
	spawner.name = "Players"
	root.add_child(spawner)
	spawner.player_spawned.connect(func(p: NetPlayer) -> void: p.add_child(NetPlayerView.new()))
	probe = load("res://net_probe.gd").new()
	probe.name = "Probe"
	root.add_child(probe)
	if role in ["server", "host"]:
		await _serve(port, role == "host")
	else:
		await _client(port, role)

func _serve(port: int, as_host: bool) -> void:
	var reports := {}
	probe.done.connect(func(peer: int, ok: bool) -> void: reports[peer] = ok)
	if session.host(port) != OK:
		print("NET_SERVER FAIL cannot host")
		quit(1)
		return
	spawner.start_server(as_host)
	print("NET_SERVER READY")
	var host_ticks := 0
	var furthest := 0.0  # how far any client's player got along -Z, remembered after it leaves
	var rejected := 0
	var most_players := 0
	var host_x := 0.0
	for i in 2400:
		await physics_frame
		if as_host and spawner.get_child_count() >= 3 and host_ticks < 60:
			spawner.player(1).local_input(Vector2(1, 0))  # the host walks 5 m to the right
			host_ticks += 1
		elif as_host:
			spawner.player(1).local_input(Vector2.ZERO)
		most_players = maxi(most_players, spawner.get_child_count())
		for child in spawner.get_children():
			var node := child as NetPlayer
			furthest = maxf(furthest, -node.position.z)
			rejected = maxi(rejected, node.rejected)
		if as_host:
			host_x = spawner.player(1).position.x
		if reports.size() >= 2:
			break
	# 120 honest inputs = 10 m. Then 300 inputs flooded in one second: one per tick is applied,
	# plus what fits the buffer: about 70, more only if the client machine runs slow.
	var flood := (furthest - 10.0) * 12.0
	var ok := reports.size() == 2 and not reports.values().has(false) and flood > 55.0 and flood < 140.0 and rejected == 0
	ok = ok and most_players == (3 if as_host else 2)
	if as_host:
		ok = ok and absf(host_x - (-1.5 + 5.0)) < 0.01
	print("NET_SERVER ", "PASS" if ok else "FAIL", " players=%d reports=%s flood_inputs_accepted=%.0f of 300%s" % [most_players, reports.values(), flood, " host_x=%.2f" % host_x if as_host else ""])
	quit(0 if ok else 1)

func _client(port: int, role: String) -> void:
	var joined := [false]
	session.joined_server.connect(func() -> void: joined[0] = true)
	session.join("127.0.0.1", port)
	for i in 900:
		await physics_frame
		if joined[0]:
			break
	if not joined[0]:
		print("NET_CLIENT FAIL could not join")
		quit(1)
		return
	var my_id := root.multiplayer.get_unique_id()
	for i in 600:  # wait until the server has spawned us and the other client
		await physics_frame
		if spawner.player(my_id) and spawner.get_child_count() >= 2 and spawner.get_children().any(func(n: Node) -> bool: return int(String(n.name)) not in [1, my_id]):
			break
	var me := spawner.player(my_id)
	if me == null:
		print("NET_CLIENT FAIL was not spawned")
		quit(1)
		return
	var ok := false
	if role == "mover":
		var start := me.position
		var worst := 0
		for i in 120:
			me.local_input(Vector2(0, -3))  # oversized on purpose: both sides clamp it to length 1
			worst = maxi(worst, me.unacknowledged())
			await physics_frame
		var predicted := me.position.z - start.z
		for i in 90:  # standing still: inputs keep flowing, so acknowledgements do too
			me.local_input(Vector2.ZERO)
			await physics_frame
		var settled := me.position.z - start.z
		ok = absf(predicted + 10.0) < 0.01 and absf(settled + 10.0) < 0.01 and me.unacknowledged() < 30
		print("NET_MOVER ", "PASS" if ok else "FAIL", " predicted=%.3f settled=%.3f worst_unacked=%d" % [predicted, settled, worst])
		for i in 60:  # a cheating client sends five inputs per tick
			for j in 5:
				me.local_input(Vector2(0, -1))
			await physics_frame
		for i in 240:  # stay connected while the observer finishes watching
			await physics_frame
	else:
		var other: NetPlayer = null
		for child in spawner.get_children():
			if int(String(child.name)) not in [1, my_id]:
				other = child
		var interpolator := RemoteInterpolator.new()
		interpolator.max_speed = 15.0  # three times the walking speed
		var received := [0]
		other.snapshot.connect(func(p: Vector3) -> void:
			interpolator.push(Time.get_ticks_usec() / 1e6, p)
			received[0] += 1)
		var start := other.position
		var last_shown := start
		var last_time := -1.0
		var fastest := 0.0
		var moved := 0.0
		for i in 450:
			me.local_input(Vector2.ZERO)
			await physics_frame
			if received[0] == 0:
				continue
			var now := Time.get_ticks_usec() / 1e6
			var shown := interpolator.sample(now)
			if last_time >= 0.0 and now - last_time > 0.001:  # speed, not step: this process can stall on a busy machine
				fastest = maxf(fastest, shown.distance_to(last_shown) / (now - last_time))
			last_shown = shown
			last_time = now
			moved = maxf(moved, start.z - other.position.z)
		# the mover walks at 5 m/s (and floods at the end): shown motion must stay near that, never a teleport
		var gap := last_shown.distance_to(other.position)  # the mover has stopped: the picture must have caught up
		ok = moved > 9.0 and fastest < 16.0 and gap < 0.2
		print("NET_OBSERVER ", "PASS" if ok else "FAIL", " saw_mover_move=%.2f m fastest_shown=%.1f m/s final_gap=%.2f m delay=%.0f ms players=%d" % [moved, fastest, gap, interpolator.current_delay() * 1000.0, spawner.get_child_count()])
		for i in 200:
			await physics_frame
	probe.finish.rpc_id(1, ok)
	for i in 30:
		await physics_frame
	quit(0 if ok else 1)
