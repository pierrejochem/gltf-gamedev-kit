---
name: gltf-asset-pipeline
description: Use when 3D models are too large, slow to load or heavy to render, or when compressing, converting or budget-checking GLB/glTF assets.
---

# Asset pipeline

Source (.blend/FBX) -> export GLB -> validate -> measure -> optimize per target -> validate -> ship.
Never overwrite source files.

## Measure first
`glbtool.py info a.glb` and `npx @gltf-transform/cli inspect a.glb`. Fix the biggest cost only:
textures (usual), triangles, draw calls, or animation data.

## Commands
```bash
npx @gltf-transform/cli validate in.glb
# Web
npx @gltf-transform/cli optimize in.glb web.glb --compress meshopt --texture-compress webp
npx gltfpack -i in.glb -o web.glb -cc -kn -km -ke          # keep names, materials, extras
# add -tc for KTX2 textures: needs the native gltfpack release, the npm build has no BasisU
npx gltfpack -i in.glb -o lod1.glb -si 0.5                 # simplify to 50% triangles
# Godot: no geometry compression or quantization
npx @gltf-transform/cli optimize in.glb godot.glb --compress false --texture-compress false
npx @gltf-transform/cli dequantize godot.glb godot.glb
```
gltf-transform 4.5.1 cannot read KHR_meshopt_compression files (which gltfpack can write).
`optimize` also merges, flattens and simplifies by default: see `optimize --help`, and keep names
your game code looks up. KTX2 encoding in gltf-transform needs KTX-Software installed.
Always re-run `compat` for the target.

## Compression choice
| Option | Geometry | Animation | Note |
|---|---|---|---|
| meshopt | yes | yes | fast decode, pairs with gzip/brotli |
| Draco | yes | no | small geometry, slower decode |
| quantization | yes | partly | GPU-native, smaller memory |
| KTX2 ETC1S / UASTC | - | - | stays compressed on the GPU; ETC1S small, UASTC for normal maps |
| WebP | - | - | small download, full size in GPU memory |

## Starting budgets (rule of thumb, not from any standard; tune by profiling)
| Target | Visible triangles | Draw calls | Texture max | Joints/character |
|---|---|---|---|---|
| Mobile web | 100-300k | < 100 | 1024 | <= 64 |
| Desktop web | 0.5-2M | < 500 | 2048 | <= 128 |
| Desktop native | 2-10M | < 2000 | 4096 | <= 256 |

Texture GPU memory: width*height*4*1.33 bytes for RGBA8 with mips (2048^2 = 22 MB).

## Gate in CI
Fail on: validator errors, `compat` blocking entries, budget overruns, missing expected clip names.
```bash
python3 -I scripts/check_assets.py assets/models --max-tris 60000 --max-draws 8 --max-texture 2048 \
  --max-texture-mb 64 --max-joints 64 --forbid KHR_draco_mesh_compression --require-clips idle,walk
```
It reads GLB and glTF (embedded, data-URI and side-file images; PNG, JPEG, WebP, KTX2 sizes),
counts triangles and draw calls per scene instance, and exits 1 on any overrun. `--json` for tools.

Fixing source files and making LODs: blender-pipeline.
