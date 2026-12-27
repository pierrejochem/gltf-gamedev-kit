---
name: gltf-format
description: Use when reading, writing, validating or debugging glTF 2.0 / GLB files: binary layout, accessors, materials, animation data, extensions.
---

# glTF 2.0 / GLB format

Baseline: glTF 2.0 (also ISO/IEC 12113:2022). Spec: https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html

## Fast path
1. Look at the file before writing code: `python3 scripts/glbtool.py info model.glb`, then `check`.
2. Before shipping to an engine: `python3 scripts/glbtool.py compat model.glb godot|three|babylon|playcanvas`.
3. `check` tests the specification's MUST rules (errors, exit 1) and main SHOULD rules (warnings).
   It does not judge extension payloads; the official validator (`npm i gltf-validator`) is the reference.
4. Read only the reference you need.

| Need | File |
|---|---|
| Bytes of a .glb, writing one, URIs | references/glb-container.md |
| JSON objects, accessors, stride, sparse, meshes | references/data-model.md |
| Materials, textures, cameras, animation, skins | references/materials-animation.md |
| Extensions, their fields and status, glTF 2.1 | references/extensions.md |

## Rules that cause most bugs
- Little-endian everywhere. Quaternions are x,y,z,w. Matrices are column-major.
- Right-handed, +Y up, asset front +Z, metres, radians. Cameras and lights look down -Z.
- A buffer view's `byteStride` applies to vertex attributes; without it data is tightly packed.
- Matrix accessors pad each column to 4 bytes.
- UV (0,0) is the TOP-left of the image.
- baseColor and emissive textures are sRGB; normal, occlusion, metallic-roughness are linear.
- Roughness = G channel, metalness = B channel, occlusion = R channel.
- A skinned mesh ignores its own node transform.
- Unknown `extensionsRequired` entry: refuse to load. Unknown `extensionsUsed` only: ignore and load.

## Untrusted files
Check every offset+length against the real buffer size, cap counts before allocating, walk nodes
iteratively and detect cycles, refuse remote and path-escaping URIs, limit image dimensions.

## Scripts (Python 3, stdlib only)
`glbtool.py` info | check | compat | dump | pack | unpack. `gltf_check.py` holds the rules. `meshopt_decode.py` decodes
KHR/EXT_meshopt_compression (matched meshoptimizer 1.3 on 158 generated cases, within 1 ULP on filters).
Draco-compressed geometry is not decoded here; use the Draco library.
