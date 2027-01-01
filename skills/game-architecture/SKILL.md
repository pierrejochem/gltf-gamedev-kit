---
name: game-architecture
description: Use for game systems and tech: engines, netcode, levels, buildings, worlds, physics, AI, bots, camera, saves.
---

# Game architecture

| Need | File |
|---|---|
| Maps, level pipeline, navigation | references/maps.md |
| Open world: cell streaming, state, precision, far AI | references/open-world.md |
| Physics, collision, character movement | references/physics.md |
| Multiplayer: replication, prediction, rollback, packets | references/netcode.md |
| Multiplayer: sessions, matchmaking, servers, anti-cheat, testing | references/multiplayer.md |
| Level design: process, guidance, combat spaces, multiplayer maps | references/level-design.md |
| Buildings without floating objects or holes, and the GLB check | references/buildings.md |
| Enemy and companion AI | references/ai.md |
| Bots that play like players (fill, practice, automated playtests) | references/bots.md |
| Engines compared: Godot, Unreal, Unity, Bevy, web | references/engines.md |
| Procedural levels, noise, seeded randomness | references/procedural.md |
| Cameras, sticks, mouse, aim assist | references/camera-input.md |
| Saves, settings, migrations | references/saves.md |
| Rendering, audio, UI, performance, production | references/systems.md |
| Tested code | scripts/: game_core.py, game_systems.py, game_online.py, game_bots.py, level_tools.py, building_check.py, simulate.py (`python3 scripts/selftest.py`) |

## Method
1. Pin down: genre, core loop (30 seconds of play), views, players, platforms, team, timeline,
   and the design pillars (game-design-pillars) that scope is cut against.
2. Name the two or three hardest technical risks and prototype those first.
3. Choose the engine for the team and the risks. Do not write an engine unless that is the product.
4. Define contracts early: units (metres, +Y up), asset rules, tick rate, frame and memory budgets,
   save format version, network protocol version.
5. Deliver a vertical slice before content production.
6. Record decisions with the rejected option and why.

State-of-the-art features are choices with costs. Adopt one only when a requirement needs it and the
target hardware can run it. Check current engine support before promising it.
