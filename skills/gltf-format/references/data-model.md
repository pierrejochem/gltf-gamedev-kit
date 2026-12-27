# Data model

```
asset{version,minVersion,generator,copyright}   scene  scenes[].nodes[roots]
nodes[] {children, mesh, skin, camera, weights, matrix | translation/rotation/scale}
meshes[] {primitives[] {attributes, indices, material, mode, targets[]}, weights}
accessors[] -> bufferViews[] -> buffers[]
materials[] textures[]{source,sampler} images[] samplers[]
animations[] {channels[]{sampler,target{node,path}}, samplers[]{input,output,interpolation}}
skins[] {joints[], inverseBindMatrices, skeleton}   cameras[]
```
All cross references are array indices. Node graph: disjoint trees, at most one parent.

## Document rules
- `asset.version` (and `minVersion`, not above it) is "major.minor" without leading zeros: "2.0", never "2.0.1".
  Loaders check `minVersion` first; without it, the major number of `version`.
- Arrays are omitted rather than left empty. Names are optional and not unique: never key logic on them
  without checking for duplicates.
- `extensionsRequired` is a subset of `extensionsUsed`; every `extensions` object is listed there.
- `extras` (any object) holds application data. Integers may be written as `1e2` or `100.0`.
- A scene lists root nodes only. No `scene` property: the client may render nothing until asked.
  No scenes at all: treat the file as a library.
- A `matrix` has no shear or projection (last row 0 0 0 1) and no zero column; a node has a matrix OR TRS.
  Zero scale on all axes may be used to hide a node and its children (animate scale for visibility).

## Accessors
componentType: 5120 i8, 5121 u8, 5122 i16, 5123 u16, 5125 u32, 5126 f32.
type -> components: SCALAR 1, VEC2 2, VEC3 3, VEC4 4, MAT2 4, MAT3 9, MAT4 16.

Normalized to float:
```
i8  max(c/127,-1)     u8  c/255
i16 max(c/32767,-1)   u16 c/65535
```
Element i starts at `bufferView.byteOffset + accessor.byteOffset + i * stride`,
stride = `byteStride` or element size.
View must hold `accessor.byteOffset + (count-1)*stride + elementSize`.
Offsets are multiples of the component size; vertex attributes are 4-byte aligned.
`byteStride`: vertex data only, multiple of 4 in 4..252; required when accessors share a view.
`target` 34962 vertex / 34963 index: vertex and index data only. A view carries one kind of data
(vertex, index, inverse bind matrices, image). `normalized` is illegal on u32 and f32.
No bufferView: all zeros (and then `byteOffset` is illegal).
Matrix column size = rows*componentSize rounded up to 4 (MAT3 of u8 = 12 bytes).

`min`/`max` are required for POSITION and animation input; stored un-normalized.

## Sparse accessors
```
values = read bufferView, or all zeros if absent
for j in 0..sparse.count-1: values[indices[j]] = sparseValues[j]
```
indices: u8/u16/u32, strictly increasing, tightly packed. Replacement values tightly packed.
`count` is 1..accessor.count; its views have no `byteStride`/`target`; `min`/`max` describe the result.

## Primitives
mode: 0 points, 1 lines, 2 line loop, 3 line strip, 4 triangles (default), 5 strip, 6 fan.
```
strip i: (v[i], v[i+1+i%2], v[i+2-i%2])
fan   i: (v[i+1], v[i+2], v[0])
```
Attributes and allowed types:
| Semantic | Type | Components |
|---|---|---|
| POSITION, NORMAL | VEC3 | f32 |
| TANGENT | VEC4 (w = +-1) | f32 |
| TEXCOORD_n | VEC2 | f32, unorm8, unorm16 |
| COLOR_n (linear) | VEC3/4 | f32, unorm8, unorm16 |
| JOINTS_n | VEC4 | u8, u16 |
| WEIGHTS_n | VEC4 | f32, unorm8, unorm16 |

Custom attributes start with `_` (extension ones are `EXT_name:ATTR`). Set indices start at 0, have no
gaps or leading zeros. All attributes have equal counts; COLOR_0 stays in 0..1.
Indices are unsigned SCALAR and never hold the type's maximum value (primitive restart).
Vertex count: lines even, triangles divisible by 3, strips and fans >= 3. Avoid degenerate triangles.
No POSITION: skip the primitive unless an extension supplies it.
Clients should support at least TEXCOORD_0/1, COLOR_0 and one JOINTS_0/WEIGHTS_0 pair.
No NORMAL: use flat normals and ignore tangents. No TANGENT with a normal map: MikkTSpace.
Bitangent = cross(N, T.xyz) * T.w.

## Winding
CCW is front. If det(node world matrix) < 0 the front is CW (mirrored instance).
For skinned meshes use the skeleton root's determinant.

## Morph targets
Deltas for POSITION, NORMAL, TANGENT (VEC3: handedness cannot move), TEXCOORD, COLOR
(f32, unorm8/16; TEXCOORD and COLOR deltas may also be snorm8/16). Only attributes the base has.
`A' = A + sum(w_m * dA_m)`. node.weights overrides mesh.weights; default zeros.
Every primitive with targets has the same number; the count is the mesh's. Weights are not limited
to 0..1. Support at least 8 morphed attributes; if more, keep the highest weights. Clamp COLOR_0.
No NORMAL on the base: recompute flat normals. Generated tangents: regenerate per target.
Names are conventionally in `mesh.extras.targetNames` (not in the spec).

## Skin attributes
JOINTS_n (u8/u16) and WEIGHTS_n come in pairs, four influences each. Weights are never negative;
a joint appears once per vertex with a non-zero weight; unused slots should be joint 0, weight 0.
Sum: exactly 1 for unorm storage (u8*257 + u16 values total 65535), and within about 2e-7 per
non-zero weight for floats. Renormalize after quantizing.
