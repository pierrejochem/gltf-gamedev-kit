import math, random
from shading import *
random.seed(1)
assert abs(srgb_to_linear(linear_to_srgb(0.2)) - 0.2) < 1e-12 and abs(srgb_to_linear(0.5) - 0.21404) < 1e-5
assert abs(luminance((1, 1, 1)) - 1) < 1e-12 and exposure_scale(-1) == 0.5
for r in (0.05, 0.3, 0.7, 1.0):          # D * NdotH integrates to 1 over the hemisphere
    n = 20000; total = sum(d_ggx(math.cos(t), r) * math.cos(t) * math.sin(t) for t in ((i + .5) * math.pi / 2 / n for i in range(n)))
    assert abs(total * 2 * math.pi * (math.pi / 2 / n) - 1) < 2e-3, (r, total)
assert abs(f_schlick(1, 0.04) - 0.04) < 1e-12 and abs(f_schlick(0, 0.04) - 1) < 1e-12 and abs(f0_from_ior(1.5) - 0.04) < 1e-12
assert abs(v_smith_ggx(1, 1, 1.0) - 0.25) < 1e-12          # rough surface, head-on: 1/(4*1*1)
for _ in range(500):                                         # visibility never exceeds the uncorrelated bound
    l, v, r = random.uniform(.05, 1), random.uniform(.05, 1), random.uniform(.05, 1)
    assert 0 < v_smith_ggx(l, v, r) <= 1 / (4 * l * v) + 1e-9
for tm in (tonemap_reinhard, tonemap_aces_approx, tonemap_pbr_neutral):
    prev = -1
    for i in range(200):
        y = tm((i * .1,) * 3)[0]; assert prev <= y <= 1.0 + 1e-9, (tm.__name__, i); prev = y
assert tonemap_pbr_neutral((0.5, 0.2, 0.1)) == (0.5 - 0.04, 0.2 - 0.04, 0.1 - 0.04)   # midtones kept, minus the 0.04 offset
assert max(abs(a - b) for a, b in zip(tonemap_pbr_neutral((0.02,) * 3), (0.0025,) * 3)) < 1e-12
assert abs(linear_depth(0, .1, 100) - .1) < 1e-12 and abs(linear_depth(1, .1, 100) - 100) < 1e-9
assert abs(linear_depth_reverse_z(1, .1) - .1) < 1e-12
assert fog_linear(5, 0, 10) == .5 and fog_exp(0, .1) == 0 and fog_exp2(1e9, .1) == 1
a = fog_height(50, 2, 0.0, 0.05, 0.3); b = fog_height(50, 2, 1e-9, 0.05, 0.3); assert abs(a - b) < 1e-6
assert fog_height(50, 0, 0.5, 0.05, 0.3) < fog_height(50, 0, -0.5, 0.05, 0.3)       # looking down passes through more fog
assert shadow_bias(1) < shadow_bias(.3) < shadow_bias(.01)
assert sorted(v for row in BAYER4 for v in row) == list(range(16)) and 0 < dither_threshold(5, 6) < 1
w = triplanar_weights((0, 1, 0)); assert w == (0, 1, 0) and abs(sum(triplanar_weights((.3, .5, .8))) - 1) < 1e-12
assert flipbook_uv(0.5, 0.5, 5, 4, 2) == (1.5 / 4, 1.5 / 2) and flipbook_uv(0, 0, 8, 4, 2) == (0, 0)
assert dissolve(.2, .5)[0] is False and dissolve(.9, .5) == (True, 0.0) and dissolve(.5, .5)[1] == 1.0
for _ in range(2000):
    v = [random.gauss(0, 1) for _ in range(3)]; l = math.sqrt(sum(c * c for c in v)); v = [c / l for c in v]
    d = oct_decode(*oct_encode(v)); assert max(abs(p - q) for p, q in zip(v, d)) < 1e-9
flat = (0, 0, 1); tilt = (0.6, 0, 0.8)
assert max(abs(p - q) for p, q in zip(blend_normals_rnm(flat, tilt), tilt)) < 1e-12
assert max(abs(p - q) for p, q in zip(blend_normals_rnm(tilt, flat), tilt)) < 1e-12
g = (0, -9.81, 0)                                           # closed form matches small-step integration
for drag in (0.0, 0.8):
    p, v = [0, 0, 0], [3, 4, 0]; dt = 1e-4
    for _ in range(10000):
        v = [vi + (gi - drag * vi) * dt for vi, gi in zip(v, g)]; p = [pi + vi * dt for pi, vi in zip(p, v)]
    q = particle_position((0, 0, 0), (3, 4, 0), g, drag, 1.0); assert max(abs(a - b) for a, b in zip(p, q)) < 2e-3, (drag, p, q)
n, carry, total = 0, 0.0, 0
for _ in range(600): n, carry = emit_count(25, 1 / 60, carry); total += n
assert total in (249, 250)
print("all checks passed")
