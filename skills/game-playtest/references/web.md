# Testing browser games

## web_smoke.mjs options
| Option | Meaning |
|---|---|
| `--keys KeyW,Space` | keys held during the test (`KeyboardEvent.code` names) |
| `--hold 600` | milliseconds the keys stay down |
| `--expr "..."` | JavaScript read before and after input; must change. The reliable input check |
| `--click` | click the canvas first (start screens, pointer lock) |
| `--size 390x760` | viewport; run once desktop-sized and once phone-sized |
| `--wait 2000` | milliseconds to wait for loading before the first screenshot |
| `--out DIR` | where `before.png`, `input.png` and `report.json` go |

Environment: `CHROME_PATH` (browser binary), `PLAYWRIGHT_PATH` (module location if not in the project).
It runs Chrome with software WebGL, so it works without a GPU. The reported frames per second
are therefore only comparable between runs on the same machine.

Without `--expr` the input check compares screenshots, which an animated scene passes without
any input working. Expose state and use `--expr`.

## Test hooks to add to the game
```js
if (import.meta.env?.DEV) {                    // keep out of production builds
  window.game = {
    state: () => ({ pos: player.position.toArray(), clip: currentClipName, hp: player.hp }),
    step: (dt, n = 1) => { for (let i = 0; i < n; i++) update(dt); },   // advance without waiting
    seed: s => rng.reseed(s),
    teleport: (x, y, z) => player.position.set(x, y, z),
  };
}
```
- Drive simulation from an `update(dt)` that tests can call with a fixed dt; rendering reads state only.
- All gameplay randomness from one seeded generator (skill game-architecture, `Pcg32`).
- A URL parameter to start in a given level or state (`?level=2&god=1`).

## What automated runs cannot see
Pointer lock, fullscreen, gamepads and audio playback need a real user gesture or device.
Touch controls: test at a phone viewport and on a real phone before release. Performance
numbers from software rendering say nothing about real devices: profile on the weakest target.

## Checks worth scripting next
Asset 404s (already failed by the smoke test), WebGL context loss
(`canvas.addEventListener('webglcontextlost', ...)` must pause and recover), tab hidden and
shown again (`visibilitychange`: no huge dt spike), window resize, memory growth over repeated
level loads (`renderer.info.memory` in three.js should return to its earlier values).
