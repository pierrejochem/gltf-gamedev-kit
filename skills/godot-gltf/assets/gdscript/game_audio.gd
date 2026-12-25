class_name GameAudio
## Volume sliders and varied one-shot sounds.

## slider 0..1 -> bus volume. Loudness is heard in decibels, so the slider maps to dB, and 0 mutes.
static func set_bus_volume(bus: StringName, slider: float) -> void:
	var index := AudioServer.get_bus_index(bus)
	if index < 0:
		return
	AudioServer.set_bus_mute(index, slider <= 0.0)
	AudioServer.set_bus_volume_db(index, lerpf(-40.0, 0.0, clampf(slider, 0.0, 1.0)))

## Wrap several takes of one sound so repeats differ in sample, pitch and level.
static func varied(streams: Array[AudioStream]) -> AudioStreamRandomizer:
	var randomizer := AudioStreamRandomizer.new()
	for stream in streams:
		randomizer.add_stream(-1, stream)
	randomizer.playback_mode = AudioStreamRandomizer.PLAYBACK_RANDOM_NO_REPEATS
	randomizer.random_pitch = 1.06
	randomizer.random_volume_offset_db = 1.5
	return randomizer
