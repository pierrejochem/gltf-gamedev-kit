---
name: game-playtest
description: Use after any change a player can see, hear or feel, and before saying that a game feature works, a bug is fixed or a build is ready. Also when a Godot or browser game needs an automated smoke test.
---

# Playtest with evidence

A visible change is not done until the game has run and you have looked at the result.
Reading code is not a playtest. Running a game executes its code: in a repository you do not
trust, get the user's OK first.

| Need | File |
|---|---|
| Godot: verified commands, input simulation, screenshots, unit tests | references/godot.md |
| Browser games: smoke test options, test hooks, phone viewports | references/web.md |

## Godot 4
```
python3 scripts/godot_playtest.py PROJECT --actions move_forward --watch Player:position
```
Imports the project, loads every script, scene and shader, runs the main scene, holds the
actions, saves `before.png` and `input.png`, and fails on engine errors, a blank picture or a
watched property that did not change. Evidence goes to `PROJECT/.claude/playtest/`.

## Browser games
Start the dev server, then from the project folder (needs `npm i -D playwright` and Chrome or Chromium):
```
node /path/to/this/skill/scripts/web_smoke.mjs http://localhost:5173 --keys KeyW --expr "game.player.position.z"
```
Fails on page errors, console errors, failed requests, a blank canvas, or input that changed nothing.

## Then look
Open the screenshots. The scripts prove the game runs and responds; only looking shows whether
it is right: orientation, scale, lighting, clipping, UI overlap, animation pose.

## Make the game testable
Seeded random numbers, a fixed time step, a debug way to jump to any state, and state that
tests can read (position, health, current animation). Keep these hooks out of release builds.

## Try to break it
Opposite keys together, jump spam, pause mid-action, resize, lose focus while a key is held,
reload during a save, 30 and 144 fps, very long and very short frames.

## Report
| Check | Result | Evidence |
|---|---|---|
Say plainly what was not run. A passing script is not proof of good feel: that needs a person.
