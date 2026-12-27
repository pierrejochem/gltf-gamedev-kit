# Algorithms. Code for each: ../scripts/gltf_math.py

| Topic | Function | Note |
|---|---|---|
| TRS -> matrix | compose | M = T*R*S, column-major |
| World matrices | world_matrices | iterative DFS, world = parent * local |
| Normal matrix | normal_matrix_apply | cofactors, sign of determinant |
| Matrix -> TRS | decompose | mirrored axis on x |
| Camera view, winding | view_matrix, front_face_ccw | scale ignored; det < 0 flips front |
| Quaternion interpolation | slerp | short path, nlerp when nearly equal |
| Keyframe search | find_key | binary search; cache last k for forward play |
| Animation sampling | sample | STEP, LINEAR, CUBICSPLINE, weight arrays |
| Morph / skin | morph, joint_matrices, skin_matrix | |
| Strip/fan -> list | triangles | |
| Normals / tangents | flat_normals, smooth_normals, approx_tangents | |
| Bounds | aabb, aabb_transform | Arvo, no corner loop |
| Picking | ray_aabb, ray_triangle | slabs, Moller-Trumbore |
| Projections | perspective, perspective_reverse_z, orthographic | |
| Culling | frustum_planes, aabb_in_frustum | |
| Colour | srgb_to_linear, linear_to_srgb | |
| Shading | brdf, punctual_attenuation, spot_factor | |

## Formulas
TRS matrix rows, quaternion (x,y,z,w):
```
[sx(1-2(y2+z2))  sy 2(xy-zw)     sz 2(xz+yw)     tx]
[sx 2(xy+zw)     sy(1-2(x2+z2))  sz 2(yz-xw)     ty]
[sx 2(xz-yw)     sy 2(yz+xw)     sz(1-2(x2+y2))  tz]
[0 0 0 1]
```
Decompose (no shear): t = column 3; s = column lengths (negate sx if det < 0); R = columns / s;
quaternion from R choosing the largest of trace, m00, m11, m22 for stability.

Cubic Hermite, u in [0,1], td = segment duration:
```
v = (2u3-3u2+1)v0 + (u3-2u2+u) td b0 + (-2u3+3u2) v1 + (u3-u2) td a1
```
Rotations: normalize the result.
Slerp: d = dot; if d < 0 negate the second key; if 1-d <= 1e-6 lerp and normalize.

Specular BRDF (alpha = roughness^2):
```
D = a2 / (pi ((N.H)^2 (a2-1) + 1)^2)
V = 0.5 / (NV sqrt(a2+(1-a2)NL^2) + NL sqrt(a2+(1-a2)NV^2))
F = F0 + (1-F0)(1-V.H)^5
dielectric = mix(base/pi, D*V, F with F0=0.04);  metal = D*V*F with F0=base
result = mix(dielectric, metal, metallic)
```
alpha = 0 (mirror) is singular: clamp it. Appendix B is informative: any energy-sensible mix conforms.
Its simple diffuse/specular mix gains energy at grazing angles (Kulla-Conty fixes it).

Image-based light (split sum): diffuse = irradiance(N) * diffuseColour;
specular = prefiltered(reflect(-V,N), roughness) * (F0*lut.x + lut.y), lut indexed by (NV, roughness).
Final output: exposure -> tone map -> linear_to_srgb.

## Spatial structures and performance
- BVH build: centroid bounds, split longest axis with binned SAH (12-16 bins), leaf <= 4 triangles,
  store nodes in a flat array, traverse near child first with an explicit stack.
- Broad phase: uniform grid for similar sizes, BVH for mixed sizes.
- Draw order: opaque by pipeline, material, then front-to-back; blended back-to-front.
- Instance repeated meshes; merge static meshes that share a material.
- LOD by projected size: pixels = radius * viewportHeight / (distance * tan(yfov/2)). Add 10% hysteresis.
