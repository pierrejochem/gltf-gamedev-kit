# Engine recipes. Check the API against the installed version.

The three.js, Babylon.js and PlayCanvas snippets below ran in Chrome with three r188,
Babylon.js 9.40 and PlayCanvas 2.25 (load a rigged GLB, add it to the scene, start a clip).

## three.js
```js
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {DRACOLoader} from 'three/addons/loaders/DRACOLoader.js';
import {KTX2Loader} from 'three/addons/loaders/KTX2Loader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {clone} from 'three/addons/utils/SkeletonUtils.js';

const loader = new GLTFLoader()
  .setDRACOLoader(new DRACOLoader().setDecoderPath('/draco/'))
  .setKTX2Loader(new KTX2Loader().setTranscoderPath('/basis/').detectSupport(renderer))
  .setMeshoptDecoder(MeshoptDecoder);
const gltf = await loader.loadAsync('hero.glb');
const hero = clone(gltf.scene);               // Object3D.clone breaks skinned meshes
const mixer = new THREE.AnimationMixer(hero);
mixer.clipAction(THREE.AnimationClip.findByName(gltf.animations, 'Walk')).play();
// per frame: mixer.update(dt)
```
Not in the core loader: animation_pointer, variants, node_visibility, diffuse_transmission,
gaussian_splatting, interactivity (some exist as third-party plugins: loader.register).

## Babylon.js
```js
import {LoadAssetContainerAsync} from '@babylonjs/core';
import '@babylonjs/loaders/glTF';
const container = await LoadAssetContainerAsync('hero.glb', scene);
container.addAllToScene();                    // or instantiateModelsToScene() per copy
container.animationGroups.find(a => a.name === 'Walk')?.start(true);
```
With a bundler the import is `'@babylonjs/loaders/glTF'`; with a browser import map and no bundler
write the file: `'@babylonjs/loaders/glTF/index.js'`.
Babylon is left-handed by default: the loader adds a `__root__` node doing the conversion
(measured: scaling 1, 1, -1 and a 180 degree turn).
Keep it, or set `scene.useRightHandedSystem = true` before loading.

## PlayCanvas
```js
app.assets.loadFromUrl('hero.glb', 'container', (err, asset) => {
  const hero = asset.resource.instantiateRenderEntity();
  app.root.addChild(hero);
});
```
Draco, meshopt and Basis need their WASM modules configured.

## model-viewer
```html
<script type="module" src="model-viewer.min.js"></script>
<model-viewer src="hero.glb" camera-controls autoplay animation-name="Walk"></model-viewer>
```
## Extension coverage
The table used by `glbtool.py compat` was read from three 0.188 GLTFLoader, the Babylon loader's
extension folder and PlayCanvas' glb parser. It shows that a loader recognises an extension, not
that rendering matches the reference viewer. Filament and Bevy were not checked.
