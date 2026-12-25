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
Matrix column size = rows*componentSize rounded up to 4 (MAT3 of u8 = 12 bytes).

`min`/`max` are required for POSITION and animation input; stored un-normalized.

## Sparse accessors
```
values = read bufferView, or all zeros if absent
for j in 0..sparse.count-1: values[indices[j]] = sparseValues[j]
```
indices: u8/u16/u32, strictly increasing, tightly packed. Replacement values tightly packed.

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

Custom attributes start with `_`. Index accessor never holds the type's maximum value.
No NORMAL: use flat normals and ignore tangents. No TANGENT with a normal map: MikkTSpace.
Bitangent = cross(N, T.xyz) * T.w.

## Winding
CCW is front. If det(node world matrix) < 0 the front is CW (mirrored instance).
For skinned meshes use the skeleton root's determinant.

## Morph targets
Deltas for POSITION, NORMAL, TANGENT(VEC3), TEXCOORD, COLOR.
`A' = A + sum(w_m * dA_m)`. node.weights overrides mesh.weights; default zeros.
Names are conventionally in `mesh.extras.targetNames` (not in the spec).
