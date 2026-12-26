# Export from Blender

## Before export
- Metres, scale applied, +Z up and the front facing -Y in Blender (becomes +Z forward in glTF).
- Origin where the engine should place it: feet for characters, base for props, hinge for doors.
- Principled BSDF only; image textures. Procedural nodes must be baked.
- One animation per action; push the actions you want into NLA tracks or keep them as fake users.
- Rigs: one root bone, at most 4 weights per vertex, deform bones only if controls are not needed.

## glTF exporter settings that matter
| Setting | Value |
|---|---|
| Format | GLB |
| +Y up | on |
| Apply modifiers | on for props (not with shape keys) |
| Tangents | on when normal maps are used and seams show |
| Deform bones only | on for game rigs with control bones |
| Compression | off here; apply Draco, Meshopt or KTX2 in gltf-asset-pipeline |

## Engine suffixes
| Engine | Collision from names |
|---|---|
| Godot | `-col` (mesh plus trimesh), `-convcol`, `-colonly`, `-convcolonly` |
| Unreal | `UCX_Name_00` convex hull. Reported unreliable through glTF import: enable Show Simple Collision and check, or use FBX for those meshes |
| Unity | none built in: add colliders in an AssetPostprocessor |

## Batch
```bash
for f in source/*.blend; do
  blender -b --python scripts/blender_asset.py -- "$f" --out "build/$(basename "${f%.blend}").glb"
done
```
Run it in CI from the source files, so exported assets are reproducible.
