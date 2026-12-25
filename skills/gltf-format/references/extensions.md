# Extensions (registry snapshot, December 2026)

Source: https://github.com/KhronosGroup/glTF/tree/main/extensions

| Extension | Status | Purpose |
|---|---|---|
| KHR_animation_pointer | ratified | animate any property by JSON pointer |
| KHR_draco_mesh_compression | ratified | Draco geometry compression |
| KHR_gaussian_splatting | ratified | 3D Gaussian splats |
| KHR_interactivity | ratified | behaviour graphs inside the asset |
| KHR_lights_punctual | ratified | directional, point, spot lights |
| KHR_materials_anisotropy | ratified | brushed metal |
| KHR_materials_clearcoat | ratified | lacquer layer |
| KHR_materials_diffuse_transmission | release candidate | thin translucency |
| KHR_materials_dispersion | ratified | chromatic refraction |
| KHR_materials_emissive_strength | ratified | HDR emissive multiplier |
| KHR_materials_ior | ratified | index of refraction |
| KHR_materials_iridescence | ratified | thin film |
| KHR_materials_retroreflection | ratified | retroreflectors |
| KHR_materials_sheen | ratified | cloth |
| KHR_materials_specular | ratified | dielectric specular control |
| KHR_materials_transmission | ratified | glass |
| KHR_materials_unlit | ratified | no lighting |
| KHR_materials_variants | ratified | material switching |
| KHR_materials_volume | ratified | refraction and absorption |
| KHR_mesh_quantization | ratified | integer vertex attributes |
| KHR_meshopt_compression | release candidate | meshopt buffer compression (new) |
| KHR_node_hoverability | ratified | hover flag |
| KHR_node_selectability | ratified | selection flag |
| KHR_node_visibility | ratified | hide node subtree |
| KHR_texture_basisu | ratified | KTX2 / Basis textures |
| KHR_texture_transform | ratified | UV offset, rotation, scale |
| KHR_xmp_json_ld | ratified | metadata |
| EXT_lights_ies | vendor / multi-vendor | IES light profiles |
| EXT_lights_image_based | vendor / multi-vendor | environment lighting |
| EXT_mesh_gpu_instancing | ratified | instance TRS attributes |
| EXT_mesh_manifold | vendor / multi-vendor | watertight topology |
| EXT_mesh_primitive_edge_visibility | vendor / multi-vendor | edge display |
| EXT_mesh_primitive_restart | vendor / multi-vendor | primitive restart |
| EXT_meshopt_compression | ratified | meshopt compression (original) |
| EXT_texture_astc | vendor / multi-vendor | ASTC textures |
| EXT_texture_webp | ratified | WebP textures |
| MSFT_lod | vendor / multi-vendor | levels of detail |
| GODOT_single_root | vendor / multi-vendor | single root node marker |

In progress: KHR_accessor_float64, KHR_collision_shapes, KHR_physics_rigid_bodies (review drafts),
KHR_audio_graph (proposal), KHR_materials_subsurface, KHR_texture_video (initial drafts).

## Behaviour notes
- lights_punctual: light colour linear; point/spot in candela, directional in lux; emits along node -Z;
  scale does not change range or intensity. attenuation = max(min(1-(d/range)^4,1),0)/d^2.
  Spot: a = saturate((cos - cosOuter) / max(0.001, cosInner - cosOuter)); factor a^2 (common implementation).
- texture_transform: uv' = T(offset) * R(rotation) * S(scale) * uv, with R written column-major as
  (cos, sin | -sin, cos) applied to column vectors.
- mesh_quantization: allows i8/u8/i16/u16 POSITION, NORMAL, TANGENT, TEXCOORD. Dequantize via node
  transform (static), inverse bind matrices (skinned) and texture_transform (UV). Renormalize normals.
- meshopt: decode per buffer view, modes ATTRIBUTES / TRIANGLES / INDICES, then optional filter
  OCTAHEDRAL / QUATERNION / EXPONENTIAL / COLOR. See scripts/meshopt_decode.py. In the 4-byte XOR
  channel mode the decoder rotates each delta RIGHT by the channel's high nibble.
- draco: the primitive's bufferView holds the Draco stream; accessors describe the decoded result.

## Fields (name=default, * required), from the JSON schemas
**KHR_animation_pointer**
  - `animation.channel.target.KHR_animation_pointer`: pointer*
**KHR_draco_mesh_compression**
  - `mesh.primitive.KHR_draco_mesh_compression`: bufferView*, attributes*
**KHR_gaussian_splatting**
  - `mesh.primitive.KHR_gaussian_splatting`: kernel*, colorSpace*, projection="perspective", sortingMethod="cameraDistance"
**KHR_interactivity**
  - `glTF.KHR_interactivity`: graph=0, graphs*
  - `graph.declaration`: extension, inputValueSockets, op*, outputValueSockets
  - `graph.declaration.valueSocket`: type*
  - `graph.event`: id, values
  - `graph.event.valueSocket`: type*, value
  - `graph.node.configurationValue`: value*
  - `graph.node.flowSocket`: node*, socket="in"
  - `graph.node`: configuration, declaration*, flows, values
  - `graph.node.valueSocket`: node, socket, type, value
  - `graph`: declarations, events, nodes, types, variables
  - `graph.type`: signature*
  - `graph.variable`: type*, value
**KHR_lights_punctual**
  - `glTF.KHR_lights_punctual`: lights*
  - `light`: color=[1, 1, 1], intensity=1.0, spot, type*, range
  - `light.spot`: innerConeAngle=0.0, outerConeAngle=0.7853981633974483
  - `node.KHR_lights_punctual`: light*
**KHR_materials_anisotropy**
  - `material.KHR_materials_anisotropy`: anisotropyStrength=0.0, anisotropyRotation=0.0, anisotropyTexture
**KHR_materials_clearcoat**
  - `material.KHR_materials_clearcoat`: clearcoatFactor=0.0, clearcoatTexture, clearcoatRoughnessFactor=0.0, clearcoatRoughnessTexture, clearcoatNormalTexture
**KHR_materials_diffuse_transmission**
  - `material.KHR_materials_diffuse_transmission`: diffuseTransmissionFactor=0.0, diffuseTransmissionTexture, diffuseTransmissionColorFactor=[1.0, 1.0, 1.0], diffuseTransmissionColorTexture
**KHR_materials_dispersion**
  - `material.KHR_materials_dispersion`: dispersion=0.0
**KHR_materials_emissive_strength**
  - `material.KHR_materials_emissive_strength`: emissiveStrength=1.0
**KHR_materials_ior**
  - `material.KHR_materials_ior`: ior=1.5
**KHR_materials_iridescence**
  - `material.KHR_materials_iridescence`: iridescenceFactor=0.0, iridescenceTexture, iridescenceIor=1.3, iridescenceThicknessMinimum=100.0, iridescenceThicknessMaximum=400.0, iridescenceThicknessTexture
**KHR_materials_retroreflection**
  - `material.KHR_materials_retroreflection`: retroreflectionFactor=0.0, retroreflectionTexture
**KHR_materials_sheen**
  - `material.KHR_materials_sheen`: sheenColorFactor=[0, 0, 0], sheenColorTexture, sheenRoughnessFactor=0.0, sheenRoughnessTexture
**KHR_materials_specular**
  - `material.KHR_materials_specular`: specularFactor=1.0, specularTexture, specularColorFactor=[1.0, 1.0, 1.0], specularColorTexture
**KHR_materials_transmission**
  - `material.KHR_materials_transmission`: transmissionFactor=0.0, transmissionTexture
**KHR_materials_variants**
  - `glTF.KHR_materials_variants`: variants*
  - `mesh.primitive.KHR_materials_variants`: mappings*
**KHR_materials_volume**
  - `material.KHR_materials_volume`: thicknessFactor=0.0, thicknessTexture, attenuationDistance, attenuationColor=[1.0, 1.0, 1.0]
**KHR_meshopt_compression**
  - `buffer.KHR_meshopt_compression`: fallback=false
  - `bufferView.KHR_meshopt_compression`: buffer*, byteOffset=0, byteLength*, byteStride*, count*, mode*, filter="NONE"
**KHR_node_hoverability**
  - `node.KHR_node_hoverability`: hoverable=true
**KHR_node_selectability**
  - `node.KHR_node_selectability`: selectable=true
**KHR_node_visibility**
  - `node.KHR_node_visibility`: visible=true
**KHR_texture_basisu**
  - `texture.KHR_texture_basisu`: source
**KHR_texture_transform**
  - `textureInfo.KHR_texture_transform`: offset=[0.0, 0.0], rotation=0.0, scale=[1.0, 1.0], texCoord
**KHR_xmp_json_ld**
  - `KHR_xmp_json_ld`: packet*
  - `glTF.KHR_xmp_json_ld`: packets*
**EXT_lights_ies**
  - `glTF.EXT_lights_ies`: lights*
  - `lightProfile`: uri, mimeType, bufferView
  - `node.EXT_lights_ies`: light*, multiplier=1.0, color=[1.0, 1.0, 1.0]
**EXT_lights_image_based**
  - `glTF.EXT_lights_image_based`: lights*
  - `light`: rotation=[0, 0, 0, 1], intensity=1.0, irradianceCoefficients*, specularImages*, specularImageSize*
  - `scene.EXT_lights_image_based`: light*
**EXT_mesh_gpu_instancing**
  - `glTF.EXT_mesh_gpu_instancing`: attributes
**EXT_mesh_manifold**
  - `mesh.EXT_mesh_manifold`: manifoldPrimitive*, mergeIndices, mergeValues
**EXT_mesh_primitive_edge_visibility**
  - `lineString`: indices*, material
  - `primitive.EXT_mesh_primitive_edge_visibility`: visibility, material, silhouetteNormals, lineStrings
**EXT_mesh_primitive_restart**
  - `EXT_mesh_primitive_restart`: primitiveGroups*
  - `primitiveGroup`: primitives*, indices*
**EXT_meshopt_compression**
  - `buffer.EXT_meshopt_compression`: fallback=false
  - `bufferView.EXT_meshopt_compression`: buffer*, byteOffset=0, byteLength*, byteStride*, count*, mode*, filter="NONE"
**EXT_texture_astc**
  - `texture.EXT_texture_astc`: source
**EXT_texture_webp**
  - `glTF.EXT_texture_webp`: source
**MSFT_lod**
  - `glTF.MSFT_lod`: ids

## glTF 2.1 (announced June 2026; no released spec found as of December 2026)
GLB v3 with 64-bit lengths; `shapes` (box, sphere, capsule, cylinder, plane); `boundingVolume`;
external glTF assets and a `files` array; new component types (int32, double, half, int64, uint64);
EXT_texture_webp, emissive_strength, mesh_quantization and node_visibility become required support.
https://www.khronos.org/blog/introducing-gltf-2.1-with-complex-scenes
