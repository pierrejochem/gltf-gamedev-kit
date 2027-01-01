---
name: 3d-modeling
description: Use when creating a game model: characters, props and objects, photorealism, high-poly baking, UVs, rigging, skin weights, animatable GLB.
---

# 3D modelling for games

`scripts/make_character.py` builds a rigged humanoid GLB: high-poly (about 300k triangles), base colour,
normal and occlusion-roughness-metallic maps baked onto a game mesh, fingers and eye bones, clips
`idle` and `range_of_motion`.

```bash
pip install bpy numpy          # or run it with: blender -b --python scripts/make_character.py -- hero.glb
python3 scripts/make_character.py hero.glb --spec hero.json --triangles 20000 --texture 2048
```
`hero.json`: `{"height": 1.7, "build": 1.15, "head": 1.0, "materials": {"torso": "leather", "legs": "fabric"}}`

## Objects
```bash
python3 scripts/make_prop.py crate crate.glb --material wood=assets/weathered_planks
python3 scripts/render_model.py crate.glb shots/crate --hdri scans/studio.hdr
```
Built in: `crate` (parts `wood`), `barrel` (`wood`, `hoop`), `rock` (`stone`): bevelled high-poly,
crevice grime, baked onto 1k-3k triangles. For another object, add a builder next to these.
A material is a preset or the path prefix of a texture set from the pbr-materials skill.

| Need | File |
|---|---|
| Buildings, rooms, walls: build and check them | ../game-architecture/references/buildings.md |
| Budgets, topology, UVs and baking rules | references/modeling.md |
| Skeleton, skin weights, faces, engine retargeting | references/rigging.md |
| Getting to photorealism: scans, photogrammetry, lighting check | references/photoreal.md |

## Procedure
1. Fix budget, height and materials first (references/modeling.md).
2. Build, then read the report: `unweighted_vertices` 0, `max_influences` at most 4, `stretched_edges` near 0.
3. Render or open it in the web3d-gltf viewer: front, side, back, face, hands, then the bent pose.
4. Change the spec or `volumes()` and rebuild; never fix the exported file by hand.
5. Validate the GLB (gltf-asset-pipeline) and import it into the target engine.

## Limits, say them
The mesh is decimated triangles, not hand-placed edge loops. The face is basic: no blink or speech shape
keys, no hair, no separate clothing. Hems follow the high-poly faces, so they look slightly jagged up close.
For hero characters start from a licensed or artist-made base and use this pipeline for baking and checks.
