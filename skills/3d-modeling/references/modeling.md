# Modelling rules

## Budgets (triangles / texture, one character)
| Target | Triangles | Textures | Bones |
|---|---|---|---|
| Mobile, web, crowds | 5k-15k | 1024 | up to 60 |
| PC and console, third person | 30k-80k | 2048, two sets | 80-150 |
| Hero close-up, cutscene | 100k+ | 4096, several sets | 150+ |
| First-person arms | 15k-40k | 2048 | hands fully rigged |

These are starting points; profile on the weakest device (game-performance).

## Topology for deformation
- At least three edge loops across every joint that bends: shoulder, elbow, wrist, knuckles, hip, knee.
- Loops follow the eyes and mouth if the face moves. Poles away from joints.
- Quads while authoring; triangulate on export so normals bake and render with the same split.
- Model in A-pose (arms about 45 degrees down): shoulders deform better than from a T-pose.

## High to low
1. Sculpt or remesh the high-poly; detail that changes the silhouette stays in the low mesh.
2. UV the low mesh: seams where they hide, even texel density, 4-8 px margin at 2048.
3. Bake with a small cage. Black or smeared patches mean the rays miss or hit a neighbouring part:
   separate the parts (spread fingers, A-pose) or lower the ray distance.
4. Normal maps are +Y for glTF. Keep the same tangents (export them) in bake and engine.

## Naming and units
Metres, applied transforms, feet at the origin. glTF faces +Z; Blender characters face -Y.
