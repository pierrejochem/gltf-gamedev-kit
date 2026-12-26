# Profiling

## Find the limit first
| Test | If the frame time drops | Limit |
|---|---|---|
| Render at half resolution | yes | GPU fill: overdraw, post, shadows, transparency |
| Hide all meshes but keep logic | yes | rendering: draw calls, triangles, materials, skinning |
| Pause gameplay scripts and physics | yes | CPU simulation |
| None, and time sits at 16.7 or 33.3 ms | - | vsync or frame cap |

## Tools
| Where | CPU | GPU |
|---|---|---|
| Godot | Debugger: Profiler, Monitors | Visual Profiler; `--gpu-profile` |
| Unity | Profiler, Profile Analyzer | Frame Debugger, platform tools |
| Unreal | `stat unit`, Unreal Insights | `stat gpu`, `ProfileGPU` |
| Web | DevTools Performance | `renderer.info`, Spector.js, timer queries |
| Vendor | Superluminal, Tracy, perf | RenderDoc, PIX, Nsight, Xcode GPU capture, Android GPU Inspector |

## Hitches
Record every frame and look at the spikes. Common causes: shader or pipeline compilation (pre-warm),
synchronous loading, garbage collection (pool, allocate nothing per frame), spawning bursts
(spread over frames), physics catching up (cap steps per frame).

## Web recording
```js
const rows = []; let last = performance.now();
function tick(now) { rows.push((now - last).toFixed(3)); last = now; requestAnimationFrame(tick); }
requestAnimationFrame(tick);   // later: save rows.join('\n') as run.csv
```
