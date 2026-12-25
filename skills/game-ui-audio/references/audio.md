# Game audio

Functions in backticks: `scripts/ui_audio.py`.

## Levels
- Decibels: `gain = 10^(dB/20)`. -6 dB is half amplitude; about -10 dB sounds half as loud.
- Sliders map to decibels (`slider_to_gain`), with 0 = mute. A linear slider seems to do nothing
  in its upper half.
- Leave headroom: mix so that busy scenes peak below 0 dBFS; put a limiter on the master bus.
- Rough balance to start: dialogue loudest, then player actions, threats, ambience, music under.

## Buses and ducking
master <- music, effects (<- weapons, footsteps, ambience), voice, UI.
Duck music by 6-12 dB while dialogue plays: fast attack, slow release (`duck`).
Change any gain or filter through a short ramp (`one_pole`); instant jumps click.

## 3D sound
Distance models (`distance_gain`), same as the Web Audio API:

| Model | Formula (d clamped to at least ref) |
|---|---|
| inverse | `ref / (ref + rolloff * (d - ref))` (physical; long tail) |
| linear | `1 - rolloff * (d - ref) / (max - ref)` (reaches silence at max) |
| exponential | `(d / ref)^-rolloff` |

- Give each sound a reference distance (full volume inside) and a maximum; cull beyond it.
- Stereo pan with equal power (`pan_gains`); HRTF for headphones if the engine offers it.
- Occlusion: one ray from listener to source; when blocked lower the level and low-pass (`occlusion_cutoff`).
- Doppler (`doppler_ratio`) only for fast objects; clamp it.
- Footsteps: surface type from the ground material, triggered by animation events.
- Gunshots: layers for close, distant and indoor tail; pick by distance and environment.

## Voices
Cap simultaneous voices (32-64 is common). When full, `pick_voice` steals the quietest
lowest-priority voice or drops the new sound. Limit instances per sound (a few of the same footstep).
Repetition: `variation` picks another take with small pitch and gain changes.

## Music
- Horizontal: switch sections on the next bar or beat (`beat_time`).
- Vertical: layers of one piece faded in and out by game intensity.
- Crossfade with equal power (`equal_power`); linear crossfades dip in the middle.
- Stingers for events; silence is a valid state.

## Formats
| Use | Format |
|---|---|
| Short effects | WAV (PCM), or compressed and decoded on load |
| Music, long ambience | Ogg Vorbis or Opus (web: Opus/WebM or AAC/MP4 fallback for Safari), streamed |
| Loops | formats without encoder padding (Ogg, WAV); MP3 adds gaps |
Mono for 3D-positioned sounds; stereo only for music and ambience beds. 44.1 or 48 kHz, one rate for the project.

## Browsers
- An AudioContext starts suspended until a user gesture: on the first click, key or touch call
  `context.resume()`. three.js: `listener.context.resume()`.
- three.js (verified r188): `new THREE.AudioListener()` on the camera; `new THREE.PositionalAudio(listener)`
  on the object with `setRefDistance`, `setRolloffFactor`, `setDistanceModel('inverse')`, `setMaxDistance`;
  `listener.setMasterVolume(gain)`.
- Decode with `decodeAudioData` once and reuse the buffer. Mobile browsers stop audio in the
  background: pause the game on `visibilitychange`.

## Godot 4
- Audio buses in the bottom panel; from code `AudioServer.get_bus_index(name)`,
  `set_bus_volume_db`, `set_bus_mute` (tested helper: skill godot-gltf, `assets/gdscript/game_audio.gd`).
- `AudioStreamPlayer` (no position), `AudioStreamPlayer3D` (`unit_size`, `max_distance`,
  `attenuation_model`, `max_polyphony`), `AudioStreamRandomizer` for variation.
- Import WAV for short effects, Ogg Vorbis for music; set loop points in the import dock.
- Web exports need the same first-gesture unlock.

## Faults
| Symptom | Cause |
|---|---|
| Click at start or stop | no fade: ramp 5-10 ms |
| Distortion in busy scenes | summed voices clip: lower bus levels, add a limiter |
| Phasing / flanging | the same sound started twice within milliseconds: limit instances |
| Silent on web until a click | context not resumed |
| Loop has a gap | MP3 padding, or loop points not at zero crossings |
