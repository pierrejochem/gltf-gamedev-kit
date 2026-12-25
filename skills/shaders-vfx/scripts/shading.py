"""Reference shading math in plain Python: port to any shader language. Colours are linear RGB tuples.
Run selftest.py after changes."""
import math

def saturate(x): return max(0.0, min(1.0, x))
def mix(a, b, t): return a + (b - a) * t
def smoothstep(e0, e1, x):
    t = saturate((x - e0) / (e1 - e0)); return t * t * (3 - 2 * t)
def remap(x, a, b, c, d): return c + (x - a) * (d - c) / (b - a)

# --- colour ---
def srgb_to_linear(c): return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def linear_to_srgb(c): return c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
def luminance(rgb): return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]   # Rec. 709 weights, linear input
def exposure_scale(ev): return 2.0 ** ev                                        # +1 EV doubles the light

def tonemap_reinhard(rgb): return tuple(c / (1 + c) for c in rgb)
def tonemap_aces_approx(rgb):
    """Narkowicz's fitted curve: filmic, raises contrast and desaturates highlights."""
    return tuple(saturate(c * (2.51 * c + 0.03) / (c * (2.43 * c + 0.59) + 0.14)) for c in rgb)
def tonemap_pbr_neutral(rgb):
    """Khronos PBR Neutral: keeps base colours as authored up to 0.76, compresses only highlights."""
    start, desaturation = 0.8 - 0.04, 0.15
    x = min(rgb); offset = x - 6.25 * x * x if x < 0.08 else 0.04
    c = [v - offset for v in rgb]; peak = max(c)
    if peak < start: return tuple(c)
    d = 1 - start; new_peak = 1 - d * d / (peak + d - start)
    c = [v * new_peak / peak for v in c]
    g = 1 - 1 / (desaturation * (peak - new_peak) + 1)
    return tuple(mix(v, new_peak, g) for v in c)

# --- metallic-roughness BRDF terms (as in the glTF specification, alpha = roughness squared) ---
def d_ggx(n_dot_h, roughness):
    a2 = roughness ** 4; f = n_dot_h * n_dot_h * (a2 - 1) + 1
    return a2 / (math.pi * f * f)
def v_smith_ggx(n_dot_l, n_dot_v, roughness):
    """Height-correlated visibility; already contains the 1/(4 NdotL NdotV) of the specular BRDF."""
    a2 = roughness ** 4
    gv = n_dot_l * math.sqrt(n_dot_v * n_dot_v * (1 - a2) + a2)
    gl = n_dot_v * math.sqrt(n_dot_l * n_dot_l * (1 - a2) + a2)
    return 0.5 / (gv + gl) if gv + gl > 0 else 0.0
def f_schlick(v_dot_h, f0, f90=1.0): return f0 + (f90 - f0) * (1 - saturate(v_dot_h)) ** 5
def f0_from_ior(ior): return ((ior - 1) / (ior + 1)) ** 2                      # 1.5 -> 0.04
def fresnel_rim(n_dot_v, power=3.0): return (1 - saturate(n_dot_v)) ** power

# --- depth, fog, shadows ---
def linear_depth(d, near, far):
    """View-space distance from a 0..1 depth-buffer value (standard projection, 0 = near)."""
    return near * far / (far - d * (far - near))
def linear_depth_reverse_z(d, near): return near / d                           # infinite far plane, 1 = near
def fog_linear(dist, start, end): return saturate((dist - start) / (end - start))
def fog_exp(dist, density): return 1 - math.exp(-density * dist)
def fog_exp2(dist, density): return 1 - math.exp(-(density * dist) ** 2)
def fog_height(dist, cam_y, dir_y, density, falloff):
    """Fog that thins with height, integrated along a view ray (dir_y = ray direction's y)."""
    k = falloff * dir_y
    line = (1 - math.exp(-k * dist)) / k if abs(k) > 1e-6 else dist
    return 1 - math.exp(-density * math.exp(-falloff * cam_y) * line)
def shadow_bias(n_dot_l, constant=0.0005, slope=0.002):
    """Slope-scaled depth bias: grows as the light grazes the surface."""
    return constant + slope * math.sqrt(max(0.0, 1 - n_dot_l * n_dot_l)) / max(n_dot_l, 0.05)
def soft_particle_fade(scene_depth, particle_depth, distance=0.5): return saturate((scene_depth - particle_depth) / distance)

# --- patterns ---
BAYER4 = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
def dither_threshold(px, py): return (BAYER4[py % 4][px % 4] + 0.5) / 16     # discard if alpha < threshold
def triplanar_weights(normal, sharpness=4.0):
    w = [abs(c) ** sharpness for c in normal]; s = sum(w); return tuple(c / s for c in w)
def flipbook_uv(u, v, frame, columns, rows):
    """UV of one cell in a sprite sheet whose first frame is top-left (v grows downwards)."""
    f = int(frame) % (columns * rows)
    return ((f % columns + u) / columns, (f // columns + v) / rows)
def dissolve(noise, amount, edge=0.05):
    """Returns (visible, edge_glow 0..1). Sweep amount 0 -> 1 (+edge) to dissolve."""
    return noise >= amount, 1 - smoothstep(amount, amount + edge, noise) if noise >= amount else 0.0

# --- normals ---
def oct_encode(n):
    """Unit vector -> two values in -1..1 (octahedral mapping); compact G-buffer or vertex normal storage."""
    s = abs(n[0]) + abs(n[1]) + abs(n[2]); x, y = n[0] / s, n[1] / s
    if n[2] < 0:
        x, y = (1 - abs(y)) * (1 if x >= 0 else -1), (1 - abs(x)) * (1 if y >= 0 else -1)
    return x, y
def oct_decode(x, y):
    z = 1 - abs(x) - abs(y)
    if z < 0:
        x, y = (1 - abs(y)) * (1 if x >= 0 else -1), (1 - abs(x)) * (1 if y >= 0 else -1)
    l = math.sqrt(x * x + y * y + z * z); return x / l, y / l, z / l
def reconstruct_normal_z(x, y): return math.sqrt(saturate(1 - x * x - y * y))   # two-channel normal maps
def blend_normals_rnm(base, detail):
    """Reoriented normal mapping: adds a detail normal to a base normal (both tangent space, unit)."""
    t = (base[0], base[1], base[2] + 1); u = (-detail[0], -detail[1], detail[2])
    k = (t[0] * u[0] + t[1] * u[1] + t[2] * u[2]) / t[2]
    r = (t[0] * k - u[0], t[1] * k - u[1], t[2] * k - u[2])
    l = math.sqrt(sum(c * c for c in r)); return tuple(c / l for c in r)

# --- particles ---
def particle_position(p0, v0, gravity, drag, t):
    """Closed form for constant gravity with linear drag (dv/dt = g - drag*v); drag 0 = ballistic."""
    if drag < 1e-6: return tuple(p + v * t + 0.5 * g * t * t for p, v, g in zip(p0, v0, gravity))
    e = math.exp(-drag * t)
    return tuple(p + g * t / drag + (v - g / drag) * (1 - e) / drag for p, v, g in zip(p0, v0, gravity))
def emit_count(rate, dt, carry):
    """Particles to spawn this frame and the fraction to carry over, so emission is frame-rate independent."""
    total = rate * dt + carry; n = int(total); return n, total - n
