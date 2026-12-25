# Code

## Loop and time
- Fixed step for simulation, interpolation for rendering. Never scale physics by raw frame time.
- Keep pause, slow motion and game time separate from real time (UI keeps running).
- Use timers in game time; avoid sleeping threads or wall-clock checks.

## Structure
- Composition over deep inheritance. One clear owner per piece of state.
- Input -> actions (rebindable) -> gameplay. Gameplay never reads key codes.
- Events for one-to-many notifications; direct calls when order matters.
- Explicit state machines instead of scattered booleans.
- Global singletons only for true services; pass dependencies otherwise.

## Robustness
- Handle missing assets with a visible placeholder and a log entry naming the asset.
- Validate data files at load with the file and field in the error.
- Seeded, injectable random numbers so bugs can be replayed.
- Assert invariants in development builds.

## Hot paths
- No per-frame allocations, string building, scene searches or blocking IO.
- Cache references; pool short-lived objects; process large sets in slices across frames.

## Common bugs
Frame-rate dependent lerp (use `1 - exp(-rate*dt)`), comparing floats with `==`, using freed objects
after a level change, event handlers never unsubscribed, order-dependent update logic.
