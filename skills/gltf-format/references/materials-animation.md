# Materials, textures, cameras, animation, skins

## Metallic-roughness (defaults)
| Field | Default |
|---|---|
| baseColorFactor | [1,1,1,1] (linear) |
| metallicFactor / roughnessFactor | 1 / 1 |
| emissiveFactor | [0,0,0] |
| normalTexture.scale | 1 |
| occlusionTexture.strength | 1 |
| alphaMode / alphaCutoff | OPAQUE / 0.5 |
| doubleSided | false |

final = factor * texel(linear) * COLOR_0 (base colour only).
Normal: `n = normalize((rgb*2-1) * (scale,scale,1))`. OpenGL-style: +G is up in tangent space.
Occlusion: `1 + strength*(R-1)`, indirect light only.
MASK: discard if alpha < cutoff. BLEND: draw after opaque, sorted back to front.
doubleSided: disable culling and flip the normal on back faces.
If textures must be dropped: emissive first, then occlusion, normal last.

## Textures
Images: PNG, JPEG (WebP / KTX2 via extensions). Ignore EXIF, ICC and gamma chunks.
Sampler filters: 9728 nearest, 9729 linear, 9984-9987 mipmap variants.
Wrap: 10497 repeat (default), 33071 clamp, 33648 mirrored repeat.

## Cameras
perspective{yfov, znear, zfar?, aspectRatio?}: no zfar = infinite far plane.
orthographic{xmag, ymag, znear, zfar}: xmag/ymag are HALF extents.

## Animation data
Input: f32 seconds, strictly increasing. Output by path:
translation VEC3, rotation VEC4, scale VEC3, weights SCALAR (targets * keys).
interpolation: LINEAR (default; slerp for rotation), STEP, CUBICSPLINE
(per key: in-tangents, values, out-tangents).
Outside the key range: clamp to first/last key. Duration = max of all input maxima.
Looping and playback order are NOT defined by the format.
Nodes with `matrix` cannot be TRS-animated.

## Skins
`joints[]` are node indices; `inverseBindMatrices` MAT4 f32, identity if absent.
```
jointMatrix[j] = world(joints[j]) * inverseBind[j]
skin = sum(weight_i * jointMatrix[joint_i])      over all JOINTS_n/WEIGHTS_n sets
p_world = skin * p                               (mesh node transform NOT applied)
```
Weights are non-negative and sum to 1.
