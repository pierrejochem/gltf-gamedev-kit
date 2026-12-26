---
name: blender-pipeline
description: Use for assets in Blender: headless checks and fixes, LODs, collision meshes, naming, batch export to GLB.
---

# Blender pipeline

`scripts/blender_asset.py` runs headless and never changes the input.

```bash
blender -b --python scripts/blender_asset.py -- in.fbx                      # report only
blender -b --python scripts/blender_asset.py -- in.fbx --out out.glb --lods 0.5,0.25 --collision godot
```
Without Blender installed: `pip install bpy`, then run it with that Python.

| Need | File |
|---|---|
| Export settings, naming, rigs, batch and CI use | references/export.md |

## After running
1. Read `issues` and `notes`; the script fixes transforms, doubles and normals, not UVs, holes or materials.
2. Validate the GLB (gltf-asset-pipeline) and look at it (web3d-gltf viewer).
3. Skinned meshes keep their transforms and get no collision hull; meshes with shape keys get no LODs.
4. LODs are separate meshes named `_LODn`: set visibility ranges in Godot (or rely on its own
   import LODs and skip `--lods`), and check collision actually arrived in the engine.
