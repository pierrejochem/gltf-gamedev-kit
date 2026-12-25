---
name: game-playtest
description: Use after any change the player can see or feel, and before saying a game feature works or a build is ready. Runs the game, drives input, captures screenshots and logs as evidence.
---

# Playtest with evidence

Rule: a visible change is not done until the game has run and you have looked at the result.
Running the game executes project code; get the user's OK in a repository you do not trust.

## Web games
Start the dev server, then, from the project folder, run this skill's script by its full path
(needs `npm i -D playwright` and a Chrome or Chromium):
```
node scripts/web_smoke.mjs http://localhost:5173 --out .claude/playtest --keys KeyW,Space
```
It fails on page errors, console errors, a blank canvas or input that changes nothing. Then open the
screenshots yourself: the script cannot judge whether it looks right. Also test a phone viewport
(`--size 390x760`).

## Godot
```
godot --headless --path . --import
godot --headless --path . --check-only --script res://path/to/script.gd
godot --path . --quit-after 600            # run 600 iterations, read the log
```
Headless has no picture: for visual checks run windowed and capture
`get_viewport().get_texture().get_image().save_png("user://shot.png")`.

## Make games testable
Seeded random numbers, a debug command to jump to a state, a fixed time step, readable state for
tests (position, current clip). Remove or gate hooks in release builds.

## Break it
Hold opposite keys, spam jump, pause during actions, resize, alt-tab, lose focus mid-input, reload
during a save, run at 30 and 144 fps.

## Report
| Check | Result | Evidence |
State plainly what was not run. A passing script is not proof of good feel.
