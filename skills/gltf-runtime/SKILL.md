---
name: gltf-runtime
description: Use when implementing or debugging a 3D game runtime in any language or engine-less stack - glTF loading, scene graph, transforms, animation, skinning, morphing, cameras, culling, picking, PBR shading, game loop.
---

# Runtime algorithms (language independent)

## Order of work
1. Loader (references/loader-and-loop.md) -> static meshes on screen.
2. Scene graph and camera (references/algorithms.md, transforms + camera).
3. Materials, then animation, skinning, morphing.
4. Culling, picking, batching, game loop.

## Verify every port
`scripts/gltf_math.py` is the reference implementation; `references/test-vectors.json` holds
input/output pairs keyed by function name. Turn them into unit tests in the target language FIRST,
compare with tolerance 1e-5 for f32. Run `python3 scripts/selftest.py` to check the reference.

## Conventions to fix once
Keep glTF space internally (right-handed, +Y up, metres). If the target differs, convert at one
boundary. Left-handed target: negate Z of positions/normals/tangents, negate tangent.w, negate
quaternion x and y, apply S*M*S to matrices (S = diag(1,1,-1,1)), and reverse triangle winding.

## Traps
- Slerp without the dot-sign flip takes the long way round.
- CUBICSPLINE tangents must be multiplied by the segment duration.
- Morph first, then skin, then world.
- Normals need the inverse-transpose under non-uniform scale.
- Perspective matrices differ by API depth range: OpenGL/WebGL [-1,1]; Vulkan, D3D, Metal, WebGPU [0,1].
  `frustum_planes` assumes [-1,1]; for [0,1] the near plane is row2 alone.
- `approx_tangents` is not MikkTSpace; use the MikkTSpace library for baked normal maps.
