# Loader pipeline and game architecture

## Loader
```
1 read container (GLB or JSON)           2 check asset.minVersion / version and extensionsRequired
3 fetch buffers, validate every range    4 decompress (meshopt / Draco) per view or primitive
5 decode images off the main thread      6 build GPU buffers (keep interleaving, upload views directly)
7 materials -> pipeline keys (features: maps, alphaMode, doubleSided, skin, morph, colour)
8 meshes, then nodes (two passes: create, then link children)
9 skins and animations (resolve indices to handles)
10 instantiate: assets are shared and immutable; each instance owns transforms, weights, anim state
```
Missing data defaults: material -> default material; normals -> flat; tangents -> generate.
On failure return an error naming the JSON path (e.g. meshes[2].primitives[0].indices).

## Fixed timestep
```
acc += min(frameTime, 0.25)
while acc >= dt: previous = current; simulate(current, dt); acc -= dt
render(lerp/slerp(previous, current, acc/dt))
```
## Data layout
Entities are ids; components in contiguous arrays (transform, mesh ref, animator, collider);
systems run in a fixed order: input -> gameplay -> physics -> animation -> world transforms
-> culling -> render. Mark transforms dirty and update only changed subtrees.

## Animation state
clip time, speed, loop flag (format defines none), weight. Cross-fade: blend TRS per node
(lerp t/s, slerp r, weights summing to 1), not matrices.

## Skinning on the GPU
Upload jointMatrix palette per skinned instance (uniform buffer, or texture for large rigs);
vertex shader does the weighted sum.

## Collision
Keep collision geometry separate from render geometry: primitives first, convex hulls next,
triangle meshes only for static level geometry.
