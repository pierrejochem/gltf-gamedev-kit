---
name: shaders-vfx
description: Use for shaders, materials, particles and post effects: black or pink materials, wrong colours, z-fighting, shadow artefacts, GPU cost.
---

# Shaders and VFX

| Need | File |
|---|---|
| Lighting, colour, tone mapping, depth, fog, shadows (formulas) | references/lighting-math.md |
| Effect recipes: dissolve, outline, water, hit flash, particles, decals | references/techniques.md |
| Godot shading language, three.js, WGSL: syntax and tested examples | references/engine-syntax.md |
| The same math as tested code | scripts/shading.py (`python3 scripts/selftest.py`) |

## Debug order
1. Read the compile log first. 2. Output a constant colour. 3. Output one input at a time
(`normal * 0.5 + 0.5`, UV, depth). 4. Add terms back one by one.

| Symptom | Usual cause |
|---|---|
| Pink / magenta, or invisible | compile error, or missing shader variant |
| Washed out or too dark | colour texture not marked sRGB, or encoded twice |
| Lighting swims with the camera | normal in the wrong space |
| Black with a normal map | missing tangents, or normal map decoded as sRGB |
| Sparkling pixels (NaN) | normalize(0), pow of a negative base, divide by zero |
| Flicker between surfaces | depth precision: raise the near plane, offset decals, reverse-Z |
| Dark halos on transparency | straight alpha filtered: use premultiplied alpha |
| Stripes on lit surfaces (shadow acne) | shadow bias too small; light leaking = too large |
| Banding in gradients | 8-bit output without dithering |
| Works on desktop, wrong on phone | `mediump` precision, or a missing texture format |

## Rules
- Work in linear light. Colour textures are sRGB; normal, roughness, metallic and masks are data.
- Tone map, then encode to sRGB, once, at the end.
- Name the space in every variable: `normalWorld`, `positionView`.
- Animate from a time uniform, never from frame counts.
- On mobile GPUs overdraw and texture reads cost more than arithmetic. Measure before optimizing.
- Few shader variants; warm pipelines up on the loading screen to avoid first-use hitches.

## Effects
- Fire starts on its fuel: emitter origin within the fuel's footprint, at or above its middle and at
  most 10 cm above its top. Light and smoke come from the same place. Check `fire` (skill
  kit-learning); it does not look at smoke.
- Readable before spectacular: an effect must not hide the target or a threat.
- Layer an impact: flash (under 0.1 s), sparks, dust, decal, each with its own lifetime.
- Pool emitters, cap particle counts, scale with the quality setting.
- Offer reduced flashing and camera shake.
