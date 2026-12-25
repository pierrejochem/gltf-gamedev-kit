---
name: game-playtest
description: Use after any change a player can see, hear or feel, and before saying a game feature works or a bug is fixed. Godot and browser smoke tests.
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
`scripts/` is next to this SKILL.md; use its full path.
```
python3 /path/to/this/skill/scripts/godot_playtest.py PROJECT --godot /path/to/godot \
  --actions move_forward --watch Player:position --out PROJECT/.claude/playtest/run1
```
Imports the project, loads every script, scene and shader, runs the main scene, holds the
actions, saves `before.png` and `input.png`, and fails on engine errors, a blank picture or a
watched property that did not change.
- `--actions`: input action names from project.godot, comma-separated (opposite ones together is a good break test).
- `--watch NodePath:property`: a value the input must change. `.` is the scene root; a script
  variable holding a node works too (`.:player:position`). Take the path from
  `.claude/game-profile.md` or from the scene file. If it is wrong, the result lists the scene's
  nodes. Reading code to set up the test is fine; the verdict comes only from the run.
- `--godot` (or `GODOT`) when `godot` is not on PATH. `--out` per run, or runs overwrite each
  other. `--skip-import` after the first run. `--frames`, `--warmup`, `--scene` as needed.
- Exit 0 pass, 1 the game failed, 2 the test was set up wrongly. `errors_before_input` in the
  result tells whether errors need the input or happen anyway.
- Side effects: Godot creates `.godot/` and `*.uid` files on import, as the editor would.
If the basic check fails, report that and skip the break attempts.

## Browser games
Start the dev server, then from the project folder (needs `npm i -D playwright` and Chrome or Chromium):
```
node /path/to/this/skill/scripts/web_smoke.mjs http://localhost:5173 --keys KeyW --expr "game.player.position.z"
```
Fails on page errors, console errors, failed requests, a blank canvas, or input that changed nothing.

## Multiplayer
`scripts/lag_proxy.py LISTEN_PORT SERVER_PORT --delay-ms 75 --jitter-ms 20 --loss 0.03` sits between
client and server processes on one machine and adds lag, jitter and loss to UDP traffic (ENet).
Point the client at LISTEN_PORT. Test every network feature through it, not only on localhost.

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
