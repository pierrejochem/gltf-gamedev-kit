# PBR reference (glTF metallic-roughness)

## Values that look real
| Surface | Base colour (sRGB) | Metallic | Roughness |
|---|---|---|---|
| Any non-metal | nothing darker than about 30 or brighter than 240 | 0 | by surface |
| Skin | warm mid tones | 0 | 0.4-0.65 |
| Fabric | | 0 | 0.8-1.0 |
| Leather | | 0 | 0.4-0.7 |
| Painted metal, plastic | | 0 | 0.25-0.6 |
| Bare steel / aluminium | 180-220 | 1 | 0.2-0.6 |
| Gold | about 255, 220, 150 | 1 | 0.2-0.4 |

Metallic is 0 or 1; in between only on the blurred edge of rust or dirt. No baked light or shadow in base colour.

## glTF packing
- `occlusionTexture` reads R; `metallicRoughnessTexture` reads G (roughness) and B (metallic): one ORM image.
- Base colour and emissive are sRGB; normal and ORM are linear. Normal +Y.
- Tiling: `KHR_texture_transform`. Extras when needed: `KHR_materials_clearcoat`, `_sheen` (cloth),
  `_transmission`, `_specular`, `_ior`. Check the target engine supports each one.
- Skin: subsurface is an engine shader feature, not part of core glTF.

## Delivery
KTX2 with UASTC for normal and ORM, ETC1S for colour where quality allows (gltf-asset-pipeline).
