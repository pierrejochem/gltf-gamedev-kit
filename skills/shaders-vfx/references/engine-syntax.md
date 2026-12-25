# Shader syntax by engine

## Godot 4 shading language
The shader below compiled without errors in Godot 4.8 (Compatibility renderer).
```glsl
shader_type spatial;                    // or canvas_item, particles, sky, fog
render_mode cull_disabled;              // also: unshaded, blend_add, depth_draw_always ...
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform float amount : hint_range(0.0, 1.0) = 0.3;
uniform float edge_width = 0.05;
uniform vec3 edge_color : source_color = vec3(1.0, 0.5, 0.1);
uniform sampler2D depth_tex : hint_depth_texture;
uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;

void vertex() {                         // VERTEX and NORMAL are in model space here
	VERTEX += NORMAL * 0.02 * sin(TIME * 2.0 + VERTEX.y * 4.0);
}
void fragment() {                       // NORMAL, VIEW and VERTEX are in view space here
	float n = texture(noise_tex, UV).r;
	if (n < amount) { discard; }
	float fresnel = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 5.0);
	ALBEDO = texture(albedo_tex, UV).rgb;
	EMISSION = edge_color * step(n, amount + edge_width) * 4.0 + fresnel * 0.2;
	ROUGHNESS = 0.6;
	METALLIC = 0.0;
	float d = texture(depth_tex, SCREEN_UV).r;                       // soft intersection fade
	vec4 view = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, d, 1.0);
	ALPHA = clamp((-view.z / view.w + VERTEX.z) / 0.5, 0.0, 1.0);
}
```
- `source_color` converts sRGB to linear: use it on colours and colour textures only.
  Normal maps: `hint_normal`. Data maps: no hint.
- Write outputs (`ALBEDO`, `ROUGHNESS`, `EMISSION`, `NORMAL_MAP`, `ALPHA`); Godot does the lighting.
  `void light()` customizes it per light.
- Writing `ALPHA` moves the material to the transparent pass. For cutouts use `ALPHA_SCISSOR_THRESHOLD`.
- From code: `material.set_shader_parameter("amount", 0.5)`. Per-object values without new
  materials: `instance uniform float amount;` and `mesh_instance.set_instance_shader_parameter(...)`.
- Depth reconstruction differs between the Compatibility renderer (OpenGL depth range) and
  Forward+/Mobile (reverse-Z): test the effect in the renderer you ship.
- A shader compiles when a material first uses it, and only with a real renderer: headless runs
  never report shader errors. `godot_playtest.py` (skill game-playtest) checks all shaders.

## three.js (verified with r188, WebGLRenderer)
Custom shader. The two includes apply the renderer's tone mapping and output colour space;
without them the material ignores both.
```js
const dissolve = new THREE.ShaderMaterial({
  uniforms: { amount: { value: 0.3 }, edgeColor: { value: new THREE.Color(1, 0.5, 0.1) } },
  vertexShader: `varying vec3 vPos;
    void main() { vPos = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
  fragmentShader: `uniform float amount; uniform vec3 edgeColor; varying vec3 vPos;
    float hash(vec3 p) { return fract(sin(dot(p, vec3(12.9898, 78.233, 37.719))) * 43758.5453); }
    void main() {
      float n = hash(floor(vPos * 20.0));
      if (n < amount) discard;
      gl_FragColor = vec4(mix(vec3(0.6), edgeColor * 4.0, step(n, amount + 0.05)), 1.0);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`
});
```
Extending a built-in material keeps PBR lighting, shadows and skinning:
```js
const wind = new THREE.MeshStandardMaterial({ color: 0x8899aa });
const windUniforms = { uTime: { value: 0 } };
wind.onBeforeCompile = shader => {
  shader.uniforms.uTime = windUniforms.uTime;
  shader.vertexShader = 'uniform float uTime;\n' + shader.vertexShader.replace('#include <begin_vertex>',
    '#include <begin_vertex>\n transformed += normal * 0.05 * sin(uTime * 2.0 + position.y * 4.0);');
};
wind.customProgramCacheKey = () => 'wind-v1';   // required: otherwise programs are shared wrongly
```
- Set `texture.colorSpace = THREE.SRGBColorSpace` on colour textures you load yourself
  (GLTFLoader does it for glTF materials).
- `onBeforeCompile` works only with WebGLRenderer. For WebGPURenderer (`three/webgpu`) write
  node materials with TSL (`three/tsl`); the API changes between releases, so check the installed version.
- Shader errors go to the browser console: `web_smoke.mjs` (skill game-playtest) fails on them.

## GLSL ES to WGSL (WebGPU)
A shader using every row below compiled in Chrome's WebGPU; sampling inside a branch on a varying
was rejected with "'textureSample' must only be called from uniform control flow".
| GLSL | WGSL |
|---|---|
| `vec3`, `mat4` | `vec3f`, `mat4x4f` |
| `uniform` globals | struct in `@group(g) @binding(b) var<uniform>` |
| `sampler2D` | separate `texture_2d<f32>` and `sampler` |
| `texture(s, uv)` | `textureSample(t, s, uv)`; only in fragment stage and uniform control flow, else `textureSampleLevel` |
| `in` / `out` | `@location(n)` struct fields; `@builtin(position)` |
| `mix`, `fract`, `mod(a, b)` | `mix`, `fract`, `a - b * floor(a / b)` (`%` truncates) |
| clip-space z in -1..1 | 0..1; framebuffer y points down |
