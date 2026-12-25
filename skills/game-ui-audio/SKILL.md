---
name: game-ui-audio
description: Use when building or reviewing HUD, menus, settings, touch or gamepad navigation, game sound, music, mixing or audio feedback.
---

# UI and audio

## HUD and menus
- Show what a decision needs now; put the rest away.
- UI reads game state and sends intents; it never owns rules.
- Anchor to safe areas; test 16:9, 21:9, 4:3 and a phone.
- Every screen works with mouse, keyboard, gamepad and touch where supported; visible focus, and a
  way back.
- Touch targets about 9 mm or larger; no essential hover-only information.
- Strings in tables; leave room for longer languages.
- Pause, settings and quit are reachable; settings persist.

## Audio
- Buses: master, music, effects, voice, UI, each with a slider.
- Unlock audio on the first user gesture in browsers.
- Vary repeated sounds (several samples, small pitch and volume changes).
- Limit voices with priorities; duck music under dialogue.
- Sync footsteps and reloads to animation events.
- Anything important heard must also be visible, and the reverse.
