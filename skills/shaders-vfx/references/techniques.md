# Effect recipes

Engine-neutral. Functions named in backticks are in `scripts/shading.py`.

| Effect | How | Watch for |
|---|---|---|
| Dissolve | `discard` where noise < amount; emissive band where noise < amount + edge (`dissolve`) | discard defeats early-Z on mobile; shadows need the same test |
| Hit flash | lerp colour to white by a 0.05-0.1 s uniform pulse | never more than 3 flashes per second |
| Rim / Fresnel | `pow(1 - N.V, power)` added to emission (`fresnel_rim`) | flat faces light up at grazing angles |
| Outline, inverted hull | second pass: push vertices along the normal, cull front faces, flat colour | hard edges split: bake smoothed normals into a spare attribute |
| Outline, screen space | edge-detect depth and normals in a post pass | thickness in pixels, not world units |
| Toon shading | `smoothstep` bands on N.L, or a ramp texture | apply the ramp before multiplying light colour |
| Triplanar mapping | sample by world XY, YZ, ZX; blend with `triplanar_weights` | 3 samples per texture; raise sharpness to reduce blur |
| Scrolling / flow | `uv + velocity * time`; two phases offset by half a cycle hide the reset | wrap time to keep float precision |
| Vertex wind | offset by sin(time + world position), scaled by a painted weight | update bounds, or objects are culled wrongly |
| Water | two scrolling normal maps, Fresnel blend of refraction and reflection, depth-based colour and foam | needs scene colour and depth textures |
| Soft particles | fade alpha by `(sceneDepth - particleDepth) / distance` | needs the depth texture |
| Flipbook | `flipbook_uv`; blend two frames for smooth playback | pad cells to stop bleeding at mips |
| Distortion (heat, shockwave) | offset the scene-colour UV by a normal map | objects in front get smeared: mask by depth |
| Decals | project a box onto depth, or mesh decals with depth offset | exclude characters with a mask or layer |
| Force field / intersection glow | glow where `sceneDepth - fragmentDepth` is small | same depth-texture requirement |
| Dithered transparency | `discard` by `dither_threshold` compared with alpha | sorts correctly and writes depth; looks grainy without TAA |
| Shield / hologram | scanlines from world Y, Fresnel, noise flicker | additive blending hides against bright skies |

## Transparency order
Opaque front to back, then sky, then transparent back to front with depth write off.
Premultiplied alpha (`rgb * a`, blend ONE, ONE_MINUS_SRC_ALPHA) filters correctly and lets one
material do additive (a = 0) and alpha blending. Alpha test (cutout) plus alpha-to-coverage for foliage.

## Particles
- Simulate on the GPU for large counts; on the CPU when particles must affect gameplay.
- Emission must not depend on frame rate: accumulate `rate * dt` (`emit_count`).
- Motion: `particle_position` gives the closed form with gravity and drag.
- Shape the look with curves over lifetime: size, alpha, colour, velocity.
- Budget by screen coverage, not count: big overlapping quads are the cost. Trim quads to the
  sprite, shorten lifetimes, lower resolution for smoke.
- One-shot bursts come from a pool; restart them instead of creating nodes.
- Trails and ribbons: emit a point per distance travelled, not per frame.

## Post-processing order
SSAO -> lighting -> fog -> transparent -> bloom (threshold in HDR, downsample chain) -> exposure ->
tone map -> colour grade (LUT) -> anti-aliasing or upscale -> UI.
Draw UI after tone mapping so interface colours stay as designed.

## Performance
Check overdraw view first. Then: half-resolution effects, fewer texture reads, move work from
fragment to vertex stage, avoid dependent texture reads and `discard` on tile-based mobile GPUs,
no branching on per-pixel random values, compressed textures with mipmaps.
