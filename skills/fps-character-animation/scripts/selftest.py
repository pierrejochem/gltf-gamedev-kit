import math, random, sys
from fps_anim import *

def close(a, b, tol=1e-6): assert abs(a-b) <= tol, (a, b)
random.seed(1)
rv = lambda s=1.0: tuple(random.uniform(-s, s) for _ in range(3))
for _ in range(2000):
    r, m = rv(), None
    m = add(r, mul(norm(rv()), random.uniform(.2, .6))); e = add(m, mul(norm(rv()), random.uniform(.2, .6)))
    t, pole = add(r, rv(1.5)), add(r, rv(1.0))
    l1, l2 = length(sub(m, r)), length(sub(e, m))
    nm, ne = two_bone_ik(r, m, e, t, pole)
    close(length(sub(nm, r)), l1); close(length(sub(ne, nm)), l2)
    if abs(l1-l2)+1e-3 < length(sub(t, r)) < l1+l2-1e-3: close(length(sub(ne, t)), 0)
    a, b = norm(rv()), norm(rv())
    close(length(sub(rotate(quat_from_to(a, b), a), b)), 0)
a = (0.0, 1.0, 0.0); close(length(sub(rotate(quat_from_to(a, mul(a, -1)), a), mul(a, -1))), 0)

def run(fps):
    x, v = 0.0, 0.0
    for _ in range(fps): x, v = spring(x, v, 1.0, 0.2, 1.0/fps)
    return x
close(run(30), run(240), 1e-9)

i = Inertializer(); i.transition(1.0, 0.0, 0.0, 0.0)
close(i.update(0.0, 0.1, 0.0), 1.0)
for _ in range(200): last = i.update(0.0, 0.1, 1/60)
close(last, 0.0, 1e-3)

S = [(0, 0), (0, 1), (0, -1), (1, 0), (-1, 0)]
for k, s in enumerate(S): close(blend_weights_2d(S, s)[k], 1.0)
for _ in range(500):
    w = blend_weights_2d(S, (random.uniform(-1, 1), random.uniform(-1, 1)))
    close(sum(w), 1.0); assert min(w) >= 0
close(sum(distribute_angle(0.9, [1, 2, 3])), 0.9)
body, off, turning = turn_in_place(0.0, math.radians(100))
assert turning; close(body, math.radians(30)); close(off, math.radians(70))
close(math.degrees(vfov_from_hfov(math.radians(90), 1.0)), 90)

vm, wf = math.radians(55), math.radians(90)
p = (0.2, -0.15, -0.6); q = viewmodel_to_world_view(p, vm, wf)
for k in (0, 1): close(p[k]/(-p[2]*math.tan(vm/2)), q[k]/(-q[2]*math.tan(wf/2)))

f = FootLock()
for n in range(30): out = f.update((0.001*n, 0.0, 0.0), True, 1/60)
assert f.locked is not None and out == f.locked
prev = out
for n in range(30, 90):
    out = f.update((0.001*n, 0.0, 0.0), False, 1/60)
    assert length(sub(out, prev)) < 0.02, "pop"; prev = out
close(out[0], 0.089, 1e-3)
ph = advance_phase(0.9, [0.5, 0.5], [1.0, 0.6], 1.0, 0.16); close(ph, 0.1)
print("all checks passed")
