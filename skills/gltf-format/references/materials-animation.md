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

final = factor * texel(linear) * COLOR_0 (base colour only). COLOR_0 is linear; base colour alpha is
coverage and RGB is never premultiplied. Decode sRGB BEFORE filtering (use sRGB texture formats).
Emissive: emissiveFactor * emissiveTexture in cd/m^2 (nit), so it needs exposure; default factor is black.
Do not share one texture between an sRGB slot and a linear one. ORM can share one image: R occlusion,
G roughness, B metalness.
Factors are 0..1 (brighter emission: KHR_materials_emissive_strength). No material: white, metallic 1,
roughness 1, so it looks black without lights or an environment.
Normal: `n = normalize((rgb*2-1) * (scale,scale,1))`. OpenGL-style: +G is up in tangent space.
Occlusion: `1 + strength*(R-1)`, indirect light only.
MASK: discard if alpha < cutoff (no sorting needed). BLEND: draw after opaque, sorted back to front.
OPAQUE ignores alpha. Points and lines: 1 px; unlit (base colour + emissive) without NORMAL.
A path tracer computes its own indirect light and skips the occlusion map.
doubleSided: disable culling and flip the normal on back faces.
If textures must be dropped: emissive first, then occlusion, normal last.

## Textures
Images: PNG, JPEG (WebP / KTX2 via extensions), from `uri` or `bufferView` + `mimeType` (exactly one).
Ignore EXIF (including Orientation), ICC and gamma chunks; in the browser use
`colorSpaceConversion: 'none'`. JPEG: baseline or progressive, 1 or 3 channels, 8 bit, JFIF.
No 16-bit PNG for colour textures. Greyscale spreads to RGB.
Sampler filters: 9728 nearest, 9729 linear, 9984-9987 mipmap variants.
Wrap: 10497 repeat (default), 33071 clamp, 33648 mirrored repeat (must be honoured; filters are hints).
No sampler: repeat, client's choice of filtering. Generate mipmaps; if you cannot, fall back to
nearest/linear. Resize non-power-of-two images only on platforms that need it.

## Cameras
perspective{yfov, znear, zfar?, aspectRatio?}: no zfar = infinite far plane.
orthographic{xmag, ymag, znear, zfar}: xmag/ymag are HALF extents.
All positive (ortho znear may be 0), zfar > znear, yfov in radians. A camera looks down local -Z.
View matrix = inverse of the node's rotation + translation (scale ignored); undefined for zero or
mirrored scale. Viewport aspect differs: crop or letterbox, never stretch.

## Animation data
Input: f32 seconds, strictly increasing. Output by path:
translation VEC3, rotation VEC4, scale VEC3, weights SCALAR (targets * keys).
interpolation: LINEAR (default; slerp for rotation), STEP, CUBICSPLINE
(per key: in-tangents, values, out-tangents).
Outside the key range: clamp to first/last key. The timeline starts at 0 (even if the first key is
later) and ends at the max of the used input maxima. CUBICSPLINE needs 2+ keys.
Rotation and weights output may be f32 or normalized (s)byte/(s)short.
One animation never drives the same node+path twice; a channel without `node` is ignored unless an
extension targets it (KHR_animation_pointer). Properties it does not animate keep their values.
Looping and playback order are NOT defined by the format.
Nodes with `matrix` cannot be TRS-animated.

## Skins
`joints[]` are unique node indices with a common root; `inverseBindMatrices` MAT4 f32 (last row
0 0 0 1), at least one per joint, identity if absent. `skeleton` names a common ancestor: a pivot hint,
not used in the math. Joints may carry rigid children (a sword in a hand). A node with `skin` must have
a `mesh` with JOINTS/WEIGHTS; bake any bind-shape matrix into the vertices.
```
jointMatrix[j] = world(joints[j]) * inverseBind[j]
skin = sum(weight_i * jointMatrix[joint_i])      over all JOINTS_n/WEIGHTS_n sets
p_world = skin * p                               (mesh node transform NOT applied)
```
Weights are non-negative and sum to 1.
