---
name: game-performance
description: Use when a game is slow, stutters or must meet a frame, memory or load budget: profiling, CPU/GPU limits, draw calls, hitches.
---

# Performance

Measure on the target device, fix the largest cost, measure again. Never optimize from a guess.

| Need | File |
|---|---|
| Method, profilers per engine, finding the limit | references/profiling.md |
| Budgets per platform, fixes ranked by cost, memory and loading | references/budgets.md |
| Judge a recorded run, compare before and after, gate CI | `python3 scripts/frametime.py run.csv --budget 16.7` |
| Record a run in Godot | assets/perf_probe.gd |

## Rules
1. State the budget first: target device, frame time, memory, load time.
2. Use a release build and a repeatable worst case (same camera path, same counts).
3. Judge by p99 and hitches, not average FPS.
4. Change one thing, re-record, keep it only if the numbers improve.
5. Report before and after with the device and build.

Asset size and compression: gltf-asset-pipeline.
