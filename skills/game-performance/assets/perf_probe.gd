class_name PerfProbe
extends Node
## Records frame, CPU and GPU time of each frame to a CSV for frametime.py. Add as an autoload or
## child, run the worst-case scene on the target device, then call save() (or set auto_quit_after).
@export var path := "user://perf.csv"
@export var warmup_frames := 60      ## skipped: shader compilation and first loads
@export var auto_quit_after := 0     ## recorded frames; 0 = keep recording
var _rows := PackedStringArray()
var _seen := 0
var _last := 0

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)

func _process(_delta: float) -> void:
	var now := Time.get_ticks_usec()
	var frame_ms := (now - _last) / 1000.0
	_last = now
	_seen += 1  # risk-ok: counts frames on purpose
	if _seen <= warmup_frames + 1:
		return
	var rid := get_viewport().get_viewport_rid()
	var cpu_ms := Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0 \
		+ Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0 \
		+ RenderingServer.viewport_get_measured_render_time_cpu(rid)
	_rows.append("%.3f,%.3f,%.3f" % [frame_ms, cpu_ms, RenderingServer.viewport_get_measured_render_time_gpu(rid)])
	if auto_quit_after > 0 and _rows.size() >= auto_quit_after:
		save()
		get_tree().quit()

func recorded() -> int:
	return _rows.size()

func save() -> Error:
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		return FileAccess.get_open_error()
	file.store_line("frame_ms,cpu_ms,gpu_ms")
	for row in _rows:
		file.store_line(row)
	return OK
