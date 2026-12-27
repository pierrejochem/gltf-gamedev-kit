# Getting to photorealism

Detail that was measured from reality beats detail that was computed. In order of effect:

1. **Scanned materials and models** (pbr-materials `scanned_assets.py`: Poly Haven, CC0). A scanned
   model is the shortest way to a photoreal object; reduce and rebake it for the budget (blender-pipeline).
2. **Your own photogrammetry** for a specific object: 60-200 sharp photos in overcast light, 60-80%
   overlap, three heights, nothing shiny or transparent. Reconstruct (RealityScan, Meshroom), remove
   baked light, retopologise, bake onto the game mesh.
3. **Edges and wear.** No real edge is sharp: bevel. Grime sits in crevices, wear on exposed edges,
   roughness varies across a surface even where colour does not.
4. **Lighting.** Judge under an HDRI and filmic tone mapping (`render_model.py --hdri`). Flat ambient
   light makes a good asset look plastic. Match the engine: image-based lighting and tone mapping on.
5. **Scale.** Set texel density from real size; a plank 16 cm wide with 1 m grain reads as a toy.

Humans are the hardest case: a photoreal face needs a scan or a skilled artist, subsurface skin in
the engine, eyes, hair cards and blend shapes. The character builder does not do this.
Do not scan or recreate a real person without their consent, or a protected design or character.
