# Performance

## Method
Set a frame budget (16.7 ms at 60 fps) -> reproduce a worst-case scene -> profile a release-like
build on the target -> find whether CPU, GPU, memory or IO limits -> fix the largest cost ->
measure again. Watch frame-time spikes (99th percentile), not only the average.

| Symptom | Look at |
|---|---|
| GPU time drops at lower resolution | fill rate: overdraw, post effects, shadows |
| CPU bound, many objects | draw calls, physics pairs, script updates, animation |
| Periodic hitches | garbage collection, asset loads, shader compilation |
| Long loads | uncompressed assets, synchronous IO, too much loaded up front |

## Usual fixes
Instancing and batching, LOD, culling, texture compression, simpler collision shapes, staggered AI,
async loading, shader/pipeline warm-up. Set budgets per asset class and check them in CI
(see gltf-asset-pipeline).
