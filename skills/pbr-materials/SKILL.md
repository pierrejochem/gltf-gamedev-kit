---
name: pbr-materials
description: Use when making textures or materials: photorealistic scans (CC0), photo to PBR, seamless sets for skin, fabric, metal, stone, wood, ORM packing.
---

# PBR materials

`scripts/make_material.py` writes seamless sets: basecolor (sRGB), normal (+Y), ORM and height.
Presets: skin, leather, fabric, metal, rust, stone, wood, plastic. Needs numpy.

```bash
python3 scripts/make_material.py leather --size 2048 --seed 4 --out textures/
python3 scripts/make_material.py all --size 1024 --out textures/
```

## Photorealistic sources, best first
```bash
python3 scripts/scanned_assets.py search leather                       # from Poly Haven, CC0
python3 scripts/scanned_assets.py get brown_leather --res 2k --out assets/
python3 scripts/photo_to_pbr.py wall.jpg --name wall --roughness 0.8 --out textures/   # needs Pillow
```
`get` also takes models and HDRIs (`--type` on `search`). It downloads: ask the user first. Say the
results come from Poly Haven, and keep the `.json` record it writes. Photos must be the user's own or
licensed: straight on, flat light, no reflections.

| Need | File |
|---|---|
| Real-world values, glTF channels and extensions, texture formats | references/pbr.md |

## Procedure
1. Pick the preset closest to the surface; change colours and scales in its function for a new one.
2. Set the tiling from real size: a tile covering 20 cm on a character, 1-2 m on a wall.
3. Check it lit, under two light directions, in the target renderer. A material that only looks right
   in one light usually has shading painted into the base colour or a wrong roughness.

Procedural presets are for tiling surfaces and placeholders; they do not pass for photographs up close.
