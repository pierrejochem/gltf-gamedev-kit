---
name: godot-gltf
description: Use when importing, exporting or runtime-loading glTF/GLB in Godot 4, when a model will not import or looks wrong in Godot, when writing a GLTFDocumentExtension, or when writing Godot 4 gameplay code around imported characters - controllers, animation trees, hitscan, audio, saves, loading screens.
---

# Godot 4 and glTF (checked against 4.8-stable source, December 2026)

## First checks
1. glTF/GLB is Godot's recommended 3D format (.blend and FBX2glTF go through it).
2. **An unsupported entry in `extensionsRequired` makes the import fail.**
   Run `glbtool.py compat model.glb godot` (skill gltf-format).
3. Native or built-in: GODOT_single_root, KHR_animation_pointer, KHR_lights_punctual,
   KHR_materials_emissive_strength, KHR_materials_pbrSpecularGlossiness, KHR_materials_unlit,
   KHR_node_visibility, KHR_texture_transform, KHR_texture_basisu, EXT_texture_webp,
   KHR_physics_rigid_bodies / KHR_collision_shapes (drafts), OMI_physics_*.
4. NOT built in: Draco, meshopt (KHR/EXT), KHR_mesh_quantization, clearcoat/transmission/other
   layered material extensions, EXT_mesh_gpu_instancing, KHR_materials_variants.

So for Godot export **uncompressed, unquantized** GLB (no `gltfpack -c`; if you use gltfpack add `-noq`).
To fix an incoming file (tested with gltf-transform 4.5.1 and gltfpack 1.3), then re-run compat:
- Draco or EXT_meshopt_compression: `npx @gltf-transform/cli copy in.glb mid.glb`, then
  `npx @gltf-transform/cli dequantize mid.glb out.glb`
- KHR_meshopt_compression (gltf-transform 4.5.1 cannot read it): `npx gltfpack -i in.glb -o out.glb -noq -kn -km -ke`

Godot compresses textures and builds LODs itself on import.

| Need | File |
|---|---|
| Editor import, name suffixes, Blender export | references/import.md |
| Runtime load and save, GLTFDocumentExtension | references/runtime-and-extensions.md |
| Gameplay around an imported character: controller, animation blending, weapons, audio, saves, loading | references/gameplay.md and assets/gdscript/ |

## Verify against the installed engine
APIs differ between versions. Check `config/features` in project.godot and `godot --version`; when
unsure about a class, dump the reference with `godot --headless --doctool /tmp/gdref` and read
`/tmp/gdref/doc/classes/<Class>.xml`. Test changes with skill game-playtest (`godot_playtest.py`).
