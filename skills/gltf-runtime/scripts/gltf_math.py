"""Language-neutral reference implementations (stdlib only). Port these to your language.

Conventions (glTF): right-handed, +Y up, asset front +Z, metres, radians,
quaternions (x, y, z, w), matrices are flat 16-element COLUMN-MAJOR lists.
"""
import math

# ---- vectors / quaternions / matrices ----------------------------------------
def add(a, b): return [x + y for x, y in zip(a, b)]
def sub(a, b): return [x - y for x, y in zip(a, b)]
def mul(a, s): return [x * s for x in a]
def dot(a, b): return sum(x * y for x, y in zip(a, b))
def cross(a, b): return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]
def normalize(a):
    n = math.sqrt(dot(a, a))
    return [x / n for x in a] if n > 1e-20 else list(a)

IDENTITY = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]

def mat_mul(a, b):
    """a * b (apply b first)."""
    return [sum(a[k*4+r] * b[c*4+k] for k in range(4)) for c in range(4) for r in range(4)]

def compose(t=(0, 0, 0), q=(0, 0, 0, 1), s=(1, 1, 1)):
    """M = T * R * S"""
    x, y, z, w = q
    sx, sy, sz = s
    return [(1-2*(y*y+z*z))*sx, 2*(x*y+z*w)*sx, 2*(x*z-y*w)*sx, 0,
            2*(x*y-z*w)*sy, (1-2*(x*x+z*z))*sy, 2*(y*z+x*w)*sy, 0,
            2*(x*z+y*w)*sz, 2*(y*z-x*w)*sz, (1-2*(x*x+y*y))*sz, 0,
            t[0], t[1], t[2], 1]

def local_matrix(node):
    if "matrix" in node:
        return list(node["matrix"])
    return compose(node.get("translation", (0, 0, 0)), node.get("rotation", (0, 0, 0, 1)), node.get("scale", (1, 1, 1)))

def world_matrices(nodes):
    """Iterative (no recursion limit). Returns one world matrix per node."""
    children = {c for n in nodes for c in n.get("children", [])}
    world = [None] * len(nodes)
    stack = [(i, IDENTITY) for i in range(len(nodes)) if i not in children]
    while stack:
        i, parent = stack.pop()
        world[i] = mat_mul(parent, local_matrix(nodes[i]))
        stack += [(c, world[i]) for c in nodes[i].get("children", [])]
    return world

def transform_point(m, p):
    return [m[r]*p[0] + m[4+r]*p[1] + m[8+r]*p[2] + m[12+r] for r in range(3)]

def transform_dir(m, v):
    return [m[r]*v[0] + m[4+r]*v[1] + m[8+r]*v[2] for r in range(3)]

def det3(m):
    return dot(m[0:3], cross(m[4:7], m[8:11]))

def normal_matrix_apply(m, n):
    """inverse-transpose of the upper 3x3 (cofactor form), then normalize."""
    c0, c1, c2 = cross(m[4:7], m[8:11]), cross(m[8:11], m[0:3]), cross(m[0:3], m[4:7])
    sign = -1.0 if det3(m) < 0 else 1.0
    return normalize([sign * (c0[r]*n[0] + c1[r]*n[1] + c2[r]*n[2]) for r in range(3)])

def decompose(m):
    """Matrix -> (translation, rotation, scale). Valid for matrices without shear (node matrices)."""
    cols = [m[0:3], m[4:7], m[8:11]]
    s = [math.sqrt(dot(c, c)) for c in cols]
    if det3(m) < 0:
        s[0] = -s[0]                                   # one mirrored axis carries the sign
    (a, b, c), (d, e, f), (g_, h, i) = [[x / n for x in col] for col, n in zip(cols, s)]  # columns
    trace = a + e + i
    if trace > 0:                                      # pick the largest term, for stability
        r = math.sqrt(1 + trace) * 2
        q = [(f - h) / r, (g_ - c) / r, (b - d) / r, r / 4]
    elif a > e and a > i:
        r = math.sqrt(1 + a - e - i) * 2
        q = [r / 4, (d + b) / r, (g_ + c) / r, (f - h) / r]
    elif e > i:
        r = math.sqrt(1 + e - a - i) * 2
        q = [(d + b) / r, r / 4, (h + f) / r, (g_ - c) / r]
    else:
        r = math.sqrt(1 + i - a - e) * 2
        q = [(g_ + c) / r, (h + f) / r, r / 4, (b - d) / r]
    return list(m[12:15]), normalize(q), s

def front_face_ccw(world):
    """False for mirrored instances (negative determinant): front faces are then clockwise."""
    return det3(world) >= 0

def view_matrix(world):
    """View matrix of a camera node: rotation and translation only, scale ignored.
    None when the spec leaves it undefined (zero or mirrored scale)."""
    cols = [world[0:3], world[4:7], world[8:11]]
    if any(dot(c, c) == 0 for c in cols) or det3(world) < 0:
        return None
    x, y, z = [normalize(c) for c in cols]
    t = world[12:15]
    return [x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -dot(x, t), -dot(y, t), -dot(z, t), 1]

# ---- animation ----------------------------------------------------------------
def slerp(a, b, t):
    d = dot(a, b)
    if d < 0:
        d, b = -d, mul(b, -1)
    d = min(d, 1.0)
    if 1.0 - d <= 1e-6:
        return normalize(add(mul(a, 1-t), mul(b, t)))
    th = math.acos(d)
    return add(mul(a, math.sin((1-t)*th)/math.sin(th)), mul(b, math.sin(t*th)/math.sin(th)))

def find_key(times, t):
    """Largest k with times[k] <= t (binary search). Requires times[0] <= t."""
    lo, hi = 0, len(times) - 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if times[mid] <= t:
            lo = mid
        else:
            hi = mid - 1
    return lo

def sample(times, values, t, interpolation="LINEAR", is_rotation=False, width=1):
    """values: list of vectors. For morph weights pass width=target count and 1-element vectors.
    CUBICSPLINE layout per key: width in-tangents, width values, width out-tangents."""
    cubic = interpolation == "CUBICSPLINE"
    group = width * (3 if cubic else 1)

    def block(k, part):
        base = k*group + (part*width if cubic else 0)
        return [c for v in values[base:base+width] for c in v]

    value_part = 1
    if t <= times[0]:
        return block(0, value_part)
    if t >= times[-1]:
        return block(len(times)-1, value_part)
    k = find_key(times, t)
    dt = times[k+1] - times[k]
    u = (t - times[k]) / dt
    v0, v1 = block(k, value_part), block(k+1, value_part)
    if interpolation == "STEP":
        return v0
    if interpolation == "LINEAR":
        return slerp(v0, v1, u) if is_rotation else add(mul(v0, 1-u), mul(v1, u))
    b0, a1 = block(k, 2), block(k+1, 0)
    u2, u3 = u*u, u*u*u
    out = [(2*u3-3*u2+1)*v0[i] + (u3-2*u2+u)*dt*b0[i] + (-2*u3+3*u2)*v1[i] + (u3-u2)*dt*a1[i]
           for i in range(len(v0))]
    return normalize(out) if is_rotation else out

# ---- deformation --------------------------------------------------------------
def morph(base, targets, weights):
    """base: list of vec3; targets: list of delta lists. Apply BEFORE skinning."""
    out = [list(v) for v in base]
    for deltas, w in zip(targets, weights):
        if w:
            for i, d in enumerate(deltas):
                out[i] = add(out[i], mul(d, w))
    return out

def joint_matrices(world, joints, inverse_bind=None):
    """jointMatrix[j] = world(joint node) * inverseBind[j]. The mesh node transform is ignored."""
    return [mat_mul(world[n], inverse_bind[j] if inverse_bind else IDENTITY) for j, n in enumerate(joints)]

def skin_matrix(palette, joints, weights):
    """Pass all JOINTS_n / WEIGHTS_n sets concatenated."""
    m = [0.0] * 16
    for j, w in zip(joints, weights):
        if w:
            m = [a + w*b for a, b in zip(m, palette[j])]
    return m

# ---- geometry -----------------------------------------------------------------
def triangles(indices, mode=4):
    """Expand TRIANGLES(4) / STRIP(5) / FAN(6) into a triangle list."""
    n = len(indices)
    if mode == 4:
        return [tuple(indices[i:i+3]) for i in range(0, n - n % 3, 3)]
    if mode == 5:
        return [(indices[i], indices[i+1+i % 2], indices[i+2-i % 2]) for i in range(n-2)]
    if mode == 6:
        return [(indices[i+1], indices[i+2], indices[0]) for i in range(n-2)]
    return []

def flat_normals(positions, tris):
    """Un-indexes the mesh: returns (positions, normals) with 3 vertices per triangle."""
    p, n = [], []
    for a, b, c in tris:
        fn = normalize(cross(sub(positions[b], positions[a]), sub(positions[c], positions[a])))
        p += [positions[a], positions[b], positions[c]]
        n += [fn]*3
    return p, n

def smooth_normals(positions, tris):
    """Area weighted."""
    acc = [[0.0]*3 for _ in positions]
    for a, b, c in tris:
        fn = cross(sub(positions[b], positions[a]), sub(positions[c], positions[a]))
        for i in (a, b, c):
            acc[i] = add(acc[i], fn)
    return [normalize(v) for v in acc]

def approx_tangents(positions, normals, uvs, tris):
    """Lengyel accumulation. NOT MikkTSpace: baked normal maps need real MikkTSpace
    (the glTF default); use this only for procedural or preview meshes."""
    t_acc = [[0.0]*3 for _ in positions]
    b_acc = [[0.0]*3 for _ in positions]
    for a, b, c in tris:
        e1, e2 = sub(positions[b], positions[a]), sub(positions[c], positions[a])
        du1, dv1 = uvs[b][0]-uvs[a][0], uvs[b][1]-uvs[a][1]
        du2, dv2 = uvs[c][0]-uvs[a][0], uvs[c][1]-uvs[a][1]
        d = du1*dv2 - du2*dv1
        if abs(d) < 1e-20:
            continue
        t = mul(sub(mul(e1, dv2), mul(e2, dv1)), 1/d)
        bt = mul(sub(mul(e2, du1), mul(e1, du2)), 1/d)
        for i in (a, b, c):
            t_acc[i] = add(t_acc[i], t)
            b_acc[i] = add(b_acc[i], bt)
    out = []
    for n, t, bt in zip(normals, t_acc, b_acc):
        t = normalize(sub(t, mul(n, dot(n, t))))
        # glTF UV origin is top-left, so +normal-map-Y is towards decreasing v
        w = 1.0 if dot(cross(n, t), bt) < 0 else -1.0
        out.append(t + [w])
    return out

def aabb(points):
    return [min(c) for c in zip(*points)], [max(c) for c in zip(*points)]

def aabb_transform(m, lo, hi):
    """Arvo: transform an AABB without visiting its 8 corners."""
    nlo, nhi = list(m[12:15]), list(m[12:15])
    for r in range(3):
        for c in range(3):
            a, b = m[c*4+r]*lo[c], m[c*4+r]*hi[c]
            nlo[r] += min(a, b)
            nhi[r] += max(a, b)
    return nlo, nhi

def ray_triangle(o, d, a, b, c, cull_backface=False):
    """Moller-Trumbore. Returns distance along d, or None."""
    e1, e2 = sub(b, a), sub(c, a)
    p = cross(d, e2)
    det = dot(e1, p)
    if (det < 1e-12) if cull_backface else (abs(det) < 1e-12):
        return None
    s = sub(o, a)
    u = dot(s, p)/det
    q = cross(s, e1)
    v = dot(d, q)/det
    if u < 0 or v < 0 or u+v > 1:
        return None
    t = dot(e2, q)/det
    return t if t >= 0 else None

def ray_aabb(o, d, lo, hi):
    """Slab test. Returns entry distance or None."""
    t0, t1 = 0.0, math.inf
    for i in range(3):
        if abs(d[i]) < 1e-20:
            if o[i] < lo[i] or o[i] > hi[i]:
                return None
            continue
        a, b = (lo[i]-o[i])/d[i], (hi[i]-o[i])/d[i]
        t0, t1 = max(t0, min(a, b)), min(t1, max(a, b))
    return t0 if t0 <= t1 else None

# ---- camera -------------------------------------------------------------------
def perspective(yfov, aspect, znear, zfar=None):
    """OpenGL/WebGL clip space z in [-1, 1]. zfar=None gives an infinite projection."""
    f = 1.0/math.tan(yfov/2)
    a = -1.0 if zfar is None else (zfar+znear)/(znear-zfar)
    b = -2.0*znear if zfar is None else 2*zfar*znear/(znear-zfar)
    return [f/aspect, 0, 0, 0, 0, f, 0, 0, 0, 0, a, -1, 0, 0, b, 0]

def perspective_reverse_z(yfov, aspect, znear):
    """Vulkan/D3D12/WebGPU depth [0, 1], near->1, far(infinity)->0. Flip Y yourself for Vulkan."""
    f = 1.0/math.tan(yfov/2)
    return [f/aspect, 0, 0, 0, 0, f, 0, 0, 0, 0, 0, -1, 0, 0, znear, 0]

def orthographic(xmag, ymag, znear, zfar):
    return [1/xmag, 0, 0, 0, 0, 1/ymag, 0, 0, 0, 0, 2/(znear-zfar), 0, 0, 0, (zfar+znear)/(znear-zfar), 1]

def frustum_planes(vp):
    """Gribb-Hartmann, for [-1,1] depth. vp = projection * view. Inside: dot(n,p)+d >= 0.
    A plane at infinity degenerates to n=0 and is skipped."""
    row = lambda r: [vp[r], vp[4+r], vp[8+r], vp[12+r]]
    w = row(3)
    out = []
    for r in range(3):
        for s in (1, -1):
            p = [w[i] + s*row(r)[i] for i in range(4)]
            n = math.sqrt(dot(p[:3], p[:3]))
            if n > 1e-12:
                out.append([c/n for c in p])
    return out

def aabb_in_frustum(planes, lo, hi):
    for p in planes:
        far_corner = [hi[i] if p[i] >= 0 else lo[i] for i in range(3)]
        if dot(p[:3], far_corner) + p[3] < 0:
            return False
    return True

# ---- shading ------------------------------------------------------------------
def srgb_to_linear(c): return c/12.92 if c <= 0.04045 else ((c+0.055)/1.055)**2.4
def linear_to_srgb(c): return c*12.92 if c <= 0.0031308 else 1.055*c**(1/2.4)-0.055

def brdf(n, v, l, base_color, metallic, roughness):
    """glTF Appendix B metallic-roughness BRDF (linear RGB). Multiply by light and max(N.L,0)."""
    h = normalize(add(l, v))
    nl, nv, nh, vh = dot(n, l), dot(n, v), dot(n, h), abs(dot(v, h))
    if nl <= 0 or nv <= 0:
        return [0.0]*3
    a2 = max(roughness*roughness, 1e-3)**2
    d = a2/(math.pi*(nh*nh*(a2-1)+1)**2) if nh > 0 else 0.0
    vis = 0.5/(nv*math.sqrt(a2+(1-a2)*nl*nl) + nl*math.sqrt(a2+(1-a2)*nv*nv))
    spec, fw = d*vis, (1-vh)**5
    out = []
    for c in base_color[:3]:
        fd = 0.04 + 0.96*fw
        dielectric = (1-fd)*c/math.pi + fd*spec
        metal = (c + (1-c)*fw)*spec
        out.append(dielectric*(1-metallic) + metal*metallic)
    return out

def punctual_attenuation(distance, light_range=None):
    d2 = max(distance*distance, 1e-4)
    if light_range is None:
        return 1.0/d2
    return max(min(1.0-(distance/light_range)**4, 1.0), 0.0)/d2

def spot_factor(spot_dir, to_surface, inner, outer):
    cos_i, cos_o = math.cos(inner), math.cos(outer)
    scale = 1.0/max(0.001, cos_i-cos_o)
    a = max(0.0, min(1.0, dot(normalize(spot_dir), normalize(to_surface))*scale - cos_o*scale))
    return a*a
