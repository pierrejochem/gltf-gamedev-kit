---
name: shaders-vfx
description: Use when writing or debugging shaders, particles, post-processing or visual effects in any engine, including black or pink materials, wrong colours, z-fighting and GPU slowdowns.
---

# Shaders and VFX

## Debug order
1. Compile log first. 2. Output a constant colour. 3. Output one input at a time (normal*0.5+0.5,
UV, depth). 4. Add terms back one by one.

| Symptom | Usual cause |
|---|---|
| Washed out or too dark | colour texture not sRGB, or gamma applied twice |
| Lighting swims with the camera | normals in the wrong space |
| Black with a normal map | missing tangents, or data texture decoded as sRGB |
| NaN sparkles | normalize(0), pow of a negative, divide by zero |
| Flicker between surfaces | depth precision: raise near plane, offset decals, reverse-Z |
| Halos on transparency | filtering straight alpha: use premultiplied alpha |

## Rules
- Work in linear light; tone map then encode at the end.
- State the space in names: `nWorld`, `pView`.
- Make time-based effects use a time uniform, not frame counts.
- Texture lookups and overdraw cost more than arithmetic on most mobile GPUs; measure.
- Avoid shader variant explosion; warm up pipelines before gameplay.

## Effects
- Readability before spectacle: an effect must not hide the target or a threat.
- Layer an impact: flash (very short), sparks, dust, decal; each with its own lifetime.
- Pool emitters, cap particle counts, scale with quality settings.
- Offer reduced flashing and camera shake.
