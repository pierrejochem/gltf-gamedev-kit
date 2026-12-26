# Launch

## Checklist
- Version shown in the game and in bug reports; save format versioned and migrated.
- Release build: debug commands, test keys and verbose logs removed.
- Clean-machine run on the weakest supported device; offline start; full disk; lost focus.
- Controller, keyboard, window modes, ultrawide, language switch.
- Third-party licences listed (engine, libraries, fonts, assets).
- Install, update and uninstall on a clean machine; nothing outside the game folder changes.
- Load test above the expected peak; decide what queues or switches off.
- Rollback plan: previous build kept; server accepts the previous client during rollout.

## Crash reports and telemetry
Collect crashes with symbolicated stacks (Sentry, Backtrace, platform consoles). Send few,
documented events (session, level start and end, death, crash, frame-time percentile), with
consent where required and no personal data by default. Decide what question each event answers.

## After launch
Watch crash-free rate, load time and frame time by device; fix the top crash first; ship
patches through the same pipeline; write player-facing notes.
