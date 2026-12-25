# Game UI

Functions in backticks: `scripts/ui_audio.py`.

## Scaling and layout
- Pick a design resolution (1920x1080). Scale = min(width/1920, height/1080) (`ui_scale` "fit");
  let panels anchor to edges so wider screens gain space instead of stretching.
- Anchor each widget to a corner, edge or centre of the safe rectangle (`safe_rect`, `anchor`).
  Phones have notches and rounded corners; TVs can crop about 5% per side.
- Godot: Project Settings > Display > Window > Stretch: mode `canvas_items`, aspect `expand`;
  build with Control anchors and containers; user UI scale = `get_tree().root.content_scale_factor`.
- Web: draw the HUD as HTML/CSS over the canvas (`env(safe-area-inset-*)`, `rem` units,
  `pointer-events: none` on the overlay root and `auto` on its buttons). Render the canvas at
  `devicePixelRatio`, capped (2 is a common cap) for performance.
- Minimum text height about 28 px at 1080p for TV distance, 16 px CSS on phones. Offer a text-size setting.

## Shooter HUD inventory
Crosshair (centre, reacts to spread and hits), health and armour (bottom left), ammo and weapon
(bottom right), objective and timer (top centre), minimap or compass (top), kill feed (top right),
damage direction indicators (ring around centre), interaction prompt (near centre, shows the bound key),
subtitles (bottom centre, above the HUD). Hide what is unchanged for a few seconds if the design allows.

## World markers
Project the world position with the camera's view-projection matrix, then `marker_position`:
on screen -> draw at that pixel; off screen or behind -> clamp to the edge and rotate an arrow.
Hide or shrink markers by distance; never let them cover the crosshair.

## Focus navigation (gamepad, keyboard)
- One focused widget at all times while a menu is open; set the initial focus when a screen opens.
- Directional moves go to the nearest widget in that direction (`focus_neighbour`); override
  neighbours by hand where the automatic choice surprises.
- Confirm and cancel on consistent buttons; cancel always goes back one level.
- Hold-to-confirm for destructive actions. Remember the last focused item per screen.
- Show glyphs for the device used last; switch when the player touches another device.

## Screen flow
A stack of screens: push to open, pop to go back; only the top screen takes input.
Gameplay input is disabled while a menu is on top. Pause stops simulation time, not UI animation.

## Text and localization
- Keys, not literals: `tr("HUD_AMMO")`. Placeholders by name (`{count}`), plural rules per language.
- Fonts must cover the shipped languages (CJK, Cyrillic, Arabic need their own fonts and, for
  right-to-left, mirrored layouts).
- `text_fits` gives a quick overflow check; auto-shrink or wrap rather than clip.
- Numbers: `format_time`, thousands separators and decimal marks by locale.

## Accessibility
- Contrast: text 4.5:1 against its background, large text 3:1 (`contrast_ratio`). Put a dark
  plate or outline behind text drawn over the game.
- Never colour alone: add shape, icon or text. Offer colour-blind palettes for team colours.
- Subtitles with speaker names, size and background options. Captions for important sounds.
- Remappable controls, hold/toggle options, adjustable stick deadzones, one-handed presets.
- Options to reduce screen shake, flashes and motion blur; field-of-view slider.
- Touch targets at least about 9 mm (48 px at 160 dpi); no essential hover-only information.

## Feel
Respond within one frame to press, hover and focus (sound and motion). Animate 0.1-0.2 s with
easing; never block input on an animation. Damage numbers and hit markers are UI: pool them.
