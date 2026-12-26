# Budgets and fixes

## Starting budgets (tune on the real device)
| Target | Frame | Draw calls | Triangles on screen |
|---|---|---|---|
| PC / current console | 16.7 ms | 2000-5000 | several million |
| Handheld PC | 16.7-33 ms | 1000-2000 | 1-2 million |
| Mobile | 16.7-33 ms | 100-300 | 100-500 thousand |
| Web on phones | 16.7-33 ms | under 150 | under 300 thousand |
| VR (90 Hz) | 11.1 ms, both eyes | keep low | per headset |

Leave about 20% headroom. Split the frame: simulation, animation, render submit, GPU.

## Fixes, usually in this order
- **Draw calls**: instancing, mesh merging per material, atlases, fewer materials.
- **GPU fill**: lower render scale with temporal upscaling, fewer overlapping transparents and
  particles, cheaper shadows (fewer lights, shorter distance, cascades), trim post effects.
- **Triangles**: LOD with hysteresis, impostors, occlusion culling.
- **CPU**: update far objects less often, spatial queries instead of all pairs, simpler collision
  shapes, animation LOD, jobs or threads for independent work.
- **Memory**: GPU texture compression (KTX2, BCn, ASTC), mipmaps with streaming, unload unused.
- **Load time**: load in the background, ship less up front, order files by first use.

## Keep it
Run a fixed benchmark scene in CI or nightly, compare with `frametime.py --baseline`, and fail
on regressions. Budget assets at import (gltf-asset-pipeline).
