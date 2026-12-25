---
name: game-architecture
description: Use when designing or reviewing the architecture of a game or one of its systems - engine choice, maps and level streaming, physics and collision, multiplayer netcode, game AI, procedural generation, camera and input, save systems, rendering, performance budgets and production plan.
---

# Game architecture

| Need | File |
|---|---|
| Maps, level pipeline, streaming, navigation | references/maps.md |
| Physics, collision, character movement | references/physics.md |
| Multiplayer | references/netcode.md |
| Enemy and companion AI | references/ai.md |
| Procedural levels, noise, seeded randomness | references/procedural.md |
| Cameras, sticks, mouse, aim assist | references/camera-input.md |
| Saves, settings, migrations | references/saves.md |
| Rendering, audio, UI, performance, production | references/systems.md |
| Tested code | scripts/game_core.py, scripts/game_systems.py (`python3 scripts/selftest.py`) |

## Method
1. Pin down: genre, core loop (30 seconds of play), views, players, platforms, team, timeline.
2. Name the two or three hardest technical risks and prototype those first.
3. Choose the engine for the team and the risks. Do not write an engine unless that is the product.
4. Define contracts early: units (metres, +Y up), asset rules, tick rate, frame and memory budgets,
   save format version, network protocol version.
5. Deliver a vertical slice before content production.
6. Record decisions with the rejected option and why.

State-of-the-art features are choices with costs. Adopt one only when a requirement needs it and the
target hardware can run it. Check current engine support before promising it.
