# Other systems

## Code structure
Layers: platform -> engine services -> simulation (no rendering imports) -> presentation -> UI.
Events between systems; data-driven tuning files; ECS where many similar entities, plain objects
otherwise.

## Rendering
Forward+ or deferred by light count and MSAA needs. PBR metallic-roughness (matches glTF), baked
lighting where static, dynamic GI only with budget; cascaded shadows; temporal AA/upscaling.
Virtualized geometry and hardware ray tracing only on targets that support them.

## AI
State machine (few states), behaviour tree (authored), utility scoring (many options), GOAP/HTN
(planning). Perception with sight cone, hearing, memory decay. Stagger updates; debug draw every
decision. Fairness: reaction delay and aim error, not hidden knowledge.

## Audio
Buses, voice limit with priority, spatialization and occlusion, footstep surface lookup from
animation events, adaptive music states, subtitles.

## UI and accessibility
Rebindable input, scalable text, colour-blind safe cues, FOV and camera-shake sliders, subtitles,
pause (single player). Localize from string tables from the start.

## Saves and live data
Versioned schema with migrations, atomic write, backup slot. Telemetry with consent, no personal data.

## Performance
Frame budget: 16.7 ms at 60 fps, 8.3 ms at 120. Split it (example at 60: simulation 3, animation 2,
render CPU 4, spare; GPU 14). Profile on the weakest target; load asynchronously; pool frequent
objects; no per-frame allocation in hot paths.

## Production
Prototype -> vertical slice -> content -> alpha (feature complete) -> beta (content complete) ->
release. CI builds every platform, asset validation gate, automated smoke run, crash reporting.
Check licences of engine, assets, fonts, audio and middleware.
