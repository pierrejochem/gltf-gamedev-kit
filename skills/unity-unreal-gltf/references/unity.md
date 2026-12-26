# Unity (not run here; checked against docs, December 2026)

- Package `com.unity.cloud.gltfast` (6.22, needs Unity 6.0 LTS or newer). Current LTS: 6.7.
- Edit time: put `.glb` in Assets; the importer builds a prefab. Export is experimental.
- Runtime:
```csharp
using GLTFast;
var gltf = new GltfImport();
if (await gltf.Load(path))                         // file path or URL
    await gltf.InstantiateMainSceneAsync(transform);
```
  Keep the GltfImport alive while instances use it; `Dispose()` it afterwards.
- Include the shaders glTFast needs in the build (Always Included or a shader variant
  collection), or materials turn pink or vanish only in builds.
- Axes: Unity is left-handed, metres. The importer converts; your own code reading glTF data must
  too.
- Compression: Draco, Meshopt and KTX2 need their add-on packages.
- Rigs: imported clips are generic. For Humanoid retargeting, use FBX or build the avatar.
- Colliders are not created: add them with an AssetPostprocessor.
