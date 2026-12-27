---
name: web3d-gltf
description: Use when loading, rendering or previewing glTF/GLB in a browser with three.js, Babylon.js, PlayCanvas or model-viewer.
---

# Web engines (versions on npm, December 2026)
three 0.188.0 | @babylonjs/core 9.40.0 | playcanvas 2.25.0 | @google/model-viewer 4.4.0 | filament 1.53.4

## Pick
three.js: rendering library, you build the game layer. Babylon.js: full engine, widest glTF
extension coverage of those checked (incl. interactivity, animation_pointer, variants).
PlayCanvas: engine with hosted editor. model-viewer: drop-in viewer, not a game engine.

## Before loading
`glbtool.py compat model.glb three|babylon|playcanvas`. Details: references/engines.md

## Delivery checklist
- meshopt or Draco for geometry, KTX2 for textures; host decoders yourself.
- Serve `.glb` as model/gltf-binary with gzip/brotli (helps meshopt a lot).
- One loader instance; cache parsed assets; clone instances.
- Dispose geometries, materials and textures when unloading.
- Handle WebGL/WebGPU context loss; cap devicePixelRatio (2 is a good ceiling).

## Model preview with movement test
`assets/preview/` (index.html, preview.js, motion.js, editor.js, editor-core.js; three.js 0.188 from
jsDelivr) opens a GLB or glTF in a Blender-style Layout: outliner, properties, Wire/Solid/Material/
Render shading, face, normal and UV checks, G/R/S with undo, axis views and a keyframe timeline.
Edits are preview-only; the file is never changed. Play moves the model with third-person, over-shoulder, first-person, front and top
cameras; pinch or wheel zooms. Idle, walk and run blend by speed with feet matched to the ground.
Humanoids get missing clips generated (skill character-motion). Jumps crouch and land with two-bone
IK, four-legged rigs fold their legs, the body leans into acceleration and tails follow through.
To preview a model, publish the files as an artifact or serve the folder with
`python3 -m http.server`. `samples.js` (Fox, Mannequin, own licences) is optional data: never read
it. Draco and KTX2 files are not supported; meshopt needs WebAssembly.
