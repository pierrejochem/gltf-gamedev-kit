#!/usr/bin/env python3
"""selftest.py [vectors.json]: checks gltf_math and writes golden vectors for ports."""
import json, math, os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import gltf_math as g

s = math.sqrt(0.5)
cases = {
    "compose": {"in": [[1, 2, 3], [0, s, 0, s], [2, 2, 2]]},
    "slerp": {"in": [[0, 0, 0, 1], [0, 1, 0, 0], 0.25]},
    "sample": {"in": [[0, 2], [[0], [1], [0], [0], [3], [0]], 0.5, "CUBICSPLINE", False, 1]},
    "triangles": {"in": [[0, 1, 2, 3, 4], 5]},
    "perspective": {"in": [1.0, 1.5, 0.1, 100.0]},
    "brdf": {"in": [[0, 0, 1], [0, 0, 1], [0, 0, 1], [0.8, 0.2, 0.1], 0.0, 0.5]},
    "punctual_attenuation": {"in": [2.0, 10.0]},
    "ray_triangle": {"in": [[0.2, 0.2, 1], [0, 0, -1], [0, 0, 0], [1, 0, 0], [0, 1, 0]]},
}
for name, c in cases.items():
    c["out"] = getattr(g, name)(*c["in"])

def close(a, b, eps=1e-9):
    return all(abs(x-y) < eps for x, y in zip(a, b)) and len(a) == len(b)

m = cases["compose"]["out"]
assert close(g.transform_point(m, [1, 0, 0]), [1, 2, 1])          # +X, scaled 2, rotated 90deg about Y
assert close(g.transform_dir(g.mat_mul(g.IDENTITY, m), [0, 0, 1]), [2, 0, 0])
q = cases["slerp"]["out"]
assert close(q, [0, math.sin(math.pi/8), 0, math.cos(math.pi/8)])
assert close(cases["sample"]["out"], [g.sample([0, 2], [[0], [1], [0], [0], [3], [0]], 0.5, "CUBICSPLINE")[0]])
assert close(g.sample([0, 2], [[0], [1], [0], [0], [3], [0]], 9, "CUBICSPLINE"), [3])
assert cases["triangles"]["out"] == [(0, 1, 2), (1, 3, 2), (2, 3, 4)]
assert abs(cases["ray_triangle"]["out"] - 1.0) < 1e-12
P = g.perspective(1.0, 1.5, 0.1, 100.0)
for z, ndc in ((-0.1, -1), (-100, 1)):
    assert abs((P[10]*z + P[14])/(-z) - ndc) < 1e-9
planes = g.frustum_planes(P)
assert g.aabb_in_frustum(planes, [-1, -1, -6], [1, 1, -4]) and not g.aabb_in_frustum(planes, [-1, -1, 4], [1, 1, 6])
assert len(g.frustum_planes(g.perspective(1.0, 1.5, 0.1))) == 5
assert abs(g.linear_to_srgb(g.srgb_to_linear(0.5)) - 0.5) < 1e-12
lo, hi = g.aabb_transform(m, [0, 0, 0], [1, 1, 1])
corners = [g.transform_point(m, [x, y, z]) for x in (0, 1) for y in (0, 1) for z in (0, 1)]
assert close(lo, g.aabb(corners)[0]) and close(hi, g.aabb(corners)[1])
tri = g.approx_tangents([[0, 0, 0], [1, 0, 0], [0, 1, 0]], [[0, 0, 1]]*3, [[0, 1], [1, 1], [0, 0]], [(0, 1, 2)])
assert close(tri[0], [1, 0, 0, 1])
# node transforms back to TRS, camera view matrix, mirrored winding
for t, q, sc in (([1, 2, 3], [0, s, 0, s], [2, 3, 4]), ([0, 0, 0], [s, 0, 0, s], [-1, 2, 2]),
                 ([5, 0, -1], [0, 0, 1, 0], [1, 1, 1]), ([0, 1, 0], [0.5, 0.5, 0.5, 0.5], [0.5, 0.5, 0.5])):
    M = g.compose(t, q, sc)
    assert close(g.compose(*g.decompose(M)), M), (t, q, sc)
world = g.compose([1, 2, 3], [0, s, 0, s], [5, 5, 5])            # camera node scaled by 5
view = g.view_matrix(world)
assert close(g.transform_point(view, [1, 2, 3]), [0, 0, 0])      # the camera sits at the view origin
assert close(g.transform_point(view, [0, 2, 3]), [0, 0, -1])     # scale ignored; -X world is ahead of it
assert g.view_matrix(g.compose(s=[-1, 1, 1])) is None            # mirrored: undefined by the spec
assert g.view_matrix(g.compose(s=[0, 1, 1])) is None
assert g.front_face_ccw(g.IDENTITY) and not g.front_face_ccw(g.compose(s=[-1, 1, 1]))
cases["decompose"] = {"in": [cases["compose"]["out"]], "out": g.decompose(cases["compose"]["out"])}
cases["view_matrix"] = {"in": [world], "out": view}
if len(sys.argv) > 1:
    with open(sys.argv[1], "w") as f:
        json.dump(cases, f, indent=1)
print("all checks passed")
