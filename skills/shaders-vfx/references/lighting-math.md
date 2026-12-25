# Lighting and colour math

Code for every formula: `scripts/shading.py`. Symbols: N normal, V to viewer, L to light,
H = normalize(L + V), all unit length and in one space.

## Colour pipeline
texture (sRGB) -> linear -> lighting (HDR, values above 1) -> exposure -> tone map -> sRGB encode -> display.
- sRGB decode: `c <= 0.04045 ? c/12.92 : pow((c+0.055)/1.055, 2.4)`. `pow(c, 2.2)` is an approximation.
- Luminance of linear RGB: `dot(rgb, vec3(0.2126, 0.7152, 0.0722))`.
- Exposure: multiply by `2^EV` before tone mapping.

| Tone mapper | Character | Use |
|---|---|---|
| Reinhard `c/(1+c)` | simple, flat highlights | debugging |
| ACES fitted (Narkowicz) | filmic contrast, hue shifts in bright colours | cinematic look |
| Khronos PBR Neutral | base colours stay as authored up to 0.76 | product-like, stylized, UI-matched colours |
| AgX | soft roll-off, little hue skew | default in recent Blender; available in Godot and three.js |

Pick one for the project; art authored under one tone mapper looks wrong under another.

## Metallic-roughness BRDF (glTF)
```
alpha    = roughness * roughness
D        = alpha^2 / (pi * ((N.H)^2 * (alpha^2 - 1) + 1)^2)                    GGX
Vis      = 0.5 / (N.L * sqrt((N.V)^2 * (1 - alpha^2) + alpha^2)
                + N.V * sqrt((N.L)^2 * (1 - alpha^2) + alpha^2))               Smith, height-correlated
F        = F0 + (1 - F0) * (1 - V.H)^5                                         Schlick
F0       = mix(vec3(0.04), baseColor, metallic)        diffuseColor = baseColor * (1 - metallic)
specular = D * Vis * F        diffuse = (1 - F) * diffuseColor / pi
out      = (diffuse + specular) * lightColor * max(N.L, 0)
```
- Clamp roughness to about 0.045 or highlights alias and D overflows in half precision.
- F0 from index of refraction: `((n-1)/(n+1))^2`; 1.5 gives 0.04.
- Image-based light: diffuse from an irradiance map or spherical harmonics; specular from a
  prefiltered environment map (mip = roughness) times a BRDF lookup table (split-sum).
- Punctual light falloff: `1/d^2`, windowed with `clamp(1 - (d/range)^4, 0, 1)^2` (KHR_lights_punctual).

## Normal mapping
```
n = texture(normalMap, uv).xyz * 2.0 - 1.0;  n.xy *= normalScale;
N = normalize(T * n.x + B * n.y + Ng * n.z);       B = cross(Ng, T) * tangent.w
```
- Tangents must match the baker (MikkTSpace is the glTF convention). glTF normal maps are +Y up
  ("OpenGL"); DirectX-style maps have green inverted.
- Two-channel maps (BC5): `z = sqrt(1 - x*x - y*y)`.
- Combine a detail normal with reoriented normal mapping (`blend_normals_rnm`), not by adding.
- Non-uniform scale: transform normals by the inverse transpose of the model matrix.

## Depth
- Standard projection (0 = near): `linear = near*far / (far - d*(far - near))`.
- Reverse-Z with infinite far plane (1 = near): `linear = near / d`. Far better precision at distance
  with a float depth buffer: prefer it for large scenes.
- Near-plane distance sets precision. Moving near from 0.01 to 0.1 gains about ten times.

## Fog
`linear`, `1 - exp(-density*d)`, `1 - exp(-(density*d)^2)`; height fog integrates density that
falls off with altitude along the ray (`fog_height`). Apply fog in linear space before tone mapping.

## Shadows
- Bias: `constant + slope * tan(angle between N and L)`; add a normal offset when acne persists.
- Soften with PCF (3x3 to 5x5 taps, rotated per pixel); contact-harden with PCSS only if budget allows.
- Cascades: split the view frustum by distance (logarithmic and linear blend), snap each cascade
  to shadow-map texels to stop shimmering when the camera moves.
- Cap shadow distance; bake static lighting where nothing moves.

## Banding and aliasing
Add noise of one output step before quantizing (`dither_threshold`, blue noise is better).
Specular aliasing: raise roughness from normal-map variance (Toksvig / LEAN idea), use mipmaps.
