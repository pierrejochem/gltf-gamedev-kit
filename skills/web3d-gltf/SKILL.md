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
`assets/preview/` (index.html, preview.js, motion.js; three.js 0.188 from jsDelivr) opens a GLB or
glTF, plays its clips and moves it with third-person, over-shoulder, first-person, front and top
cameras. Idle, walk and run blend by speed on a shared phase with feet matched to the ground; a
humanoid rig without walk or run clips gets generated ones (skill character-motion).
When asked to preview a model, publish these three files as an artifact, or serve the folder with
`python3 -m http.server`. Draco and KTX2 files are not supported; meshopt needs WebAssembly.
