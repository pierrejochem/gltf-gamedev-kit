# Editor import (Godot docs: tutorials/assets_pipeline)

Verified by importing test files in Godot 4.8: -col, -colonly, -noimp, the loop rule, and that
runtime loading (GLTFDocument) applies none of them.

## Orientation
Godot is right-handed, Y-up; camera forward is -Z, asset front is +Z (same as glTF).
For characters use `look_at(target, Vector3.UP, true)` (use_model_front) and `Vector3.MODEL_*`.

## Name suffixes (case-insensitive; separators - $ _)
| Suffix | Result |
|---|---|
| -noimp | removed |
| -col / -convcol | keep mesh, add static concave / convex collision |
| -colonly / -convcolonly | collision only |
| -occ / -occonly | occluder |
| -navmesh | navigation mesh |
| -rigid | RigidBody3D |
| -vehicle / -wheel | VehicleBody3D / VehicleWheel3D |
| clip name starts or ends with loop or cycle, any case (`walk-loop`, `runloop`, `loop_idle`) | looping animation; a separated ending is removed (`walk-loop` becomes `walk`). Trap: a clip called `Loopy` loops too |
| material -alpha / -vcol | alpha transparency / vertex colour as albedo |

Disable with `nodes/use_name_suffixes` or `nodes/use_node_type_suffixes`.

## Import dock options worth setting
Root Type, Root Scale (Apply Root Scale), Ensure Tangents (MikkTSpace), Generate LODs,
Create Shadow Meshes, Light Baking (Static Lightmaps generates UV2), Animation FPS (30 is usually
enough), Embedded Texture Handling, Import Script, Use Named Skins.
Import mode "Animation Library" imports only animations, to share them between characters.

## Exporting from Blender
Triangulate, apply transforms, rest pose, enable backface culling on materials, pack
metallic-roughness correctly. With shape keys enable "Export Deformation Bones Only".
Prefer lights authored in Godot over imported lights.

## Post-import script
```gdscript
@tool
extends EditorScenePostImport
func _post_import(scene: Node) -> Object:
    for mi in scene.find_children("*", "MeshInstance3D", true, false):
        mi.gi_mode = GeometryInstance3D.GI_MODE_DYNAMIC
    return scene
```
