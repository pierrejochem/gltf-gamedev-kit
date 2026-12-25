---
name: game-dev-best-practices
description: Use when writing, reviewing or planning game code, game feel, performance, testing, releases or team workflow, in any engine or language. Also for code reviews and "is this the right way" questions on game projects.
---

# Game development best practices

Read the file that matches the task. The project's own conventions win over these.

| Task | File |
|---|---|
| Gameplay and engine code | references/code.md |
| Game design, controls, feel, accessibility | references/design-and-feel.md |
| Frame rate, memory, loading | references/performance.md |
| Git, assets, testing, release | references/production.md |

For system design use game-architecture; for animation, fps-character-animation.

## Non-negotiables
1. Make it playable early and keep the main branch playable.
2. Measure before optimizing, on the weakest target device.
3. Keep simulation separate from rendering and input.
4. Put tuning values in data, not in code.
5. Version saves and network messages from the first release.
6. Never trust the client in multiplayer.
7. Test with real players; watch, do not explain.

## Review format
Findings ordered by severity, each with file and line, what breaks in play, and the fix.
Separate measured facts from opinion. Do not ask for a rewrite when a local fix is enough.
