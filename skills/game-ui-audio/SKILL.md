---
name: game-ui-audio
description: Use for game HUD, menus, settings, gamepad or touch navigation, world markers, localization, and game audio: mixing, volume, 3D sound, music, silent browsers.
---

# UI and audio

| Need | File |
|---|---|
| HUD, menus, scaling, focus, markers, text, accessibility | references/ui.md |
| Mixing, 3D sound, music, browser and Godot audio | references/audio.md |
| The math as tested code | scripts/ui_audio.py (`python3 scripts/selftest.py`) |

## UI rules
- Show what the next decision needs; put the rest one step away.
- UI reads game state and sends intents. It never owns rules.
- Design at one reference size, scale to fit, anchor to safe areas; test 16:9, 21:9, 4:3 and a phone.
- Every screen works with each supported input: mouse, keyboard, gamepad, touch. Visible focus,
  and a way back from everywhere.
- Text from string tables, with room for about 35% longer translations.
- Pause, settings and quit are always reachable; settings persist.

## Audio rules
- Buses: master, music, effects, voice, UI, each with a slider mapped to decibels.
- Browsers start audio suspended: resume on the first user gesture.
- Vary repeated sounds (several takes, small pitch and level changes).
- Limit voices by priority; duck music under dialogue.
- Trigger footsteps and reloads from animation events, not timers.
- Anything important that is heard is also shown, and the reverse.
