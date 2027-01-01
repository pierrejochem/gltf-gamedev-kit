"""Find floating parts, holes and slits in a level or building GLB. Stdlib only.

python3 building_check.py level.glb [--ground 0] [--tol 0.002] [--gap 0.05]
Exit 1 when something is found. Also: wall_boxes() builds a wall with openings from closed boxes.
"""
import argparse, json, math, os, re, sys
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "gltf-format", "scripts"))
import glbtool

OPEN_OK = r"ground|terrain|glass|decal|water|foliage|leaf|leaves|grass"
STRUCTURAL = r"wall|floor|roof|ceiling|slab|column|pillar|beam|stair|found"


def box_mesh(lo, size):
    """A closed box with outward faces: (positions, triangles). lo is its minimum corner."""
    p = [tuple(lo[a] + size[a] * ((i >> a) & 1) for a in range(3)) for i in range(8)]
    quads = [(0, 4, 6, 2), (1, 3, 7, 5), (0, 1, 5, 4), (2, 6, 7, 3), (0, 2, 3, 1), (4, 5, 7, 6)]
    return p, [t for a, b, c, d in quads for t in ((a, b, c), (a, c, d))]


def wall_boxes(length, height, thickness, openings=()):
    """A wall along +X as [(min corner, size)]. openings: (x, sill, width, height), not overlapping."""
    boxes, x = [], 0.0
    for left, sill, width, tall in sorted(openings):
        if left < x - 1e-9 or sill < 0 or width <= 0 or tall <= 0 or left + width > length + 1e-9 or sill + tall > height + 1e-9:
            raise ValueError("opening outside the wall or overlapping: %r" % ((left, sill, width, tall),))
        if left > x + 1e-9:
            boxes.append(((x, 0, 0), (left - x, height, thickness)))
        if sill > 1e-9:
            boxes.append(((left, 0, 0), (width, sill, thickness)))
        if height - sill - tall > 1e-9:
            boxes.append(((left, sill + tall, 0), (width, height - sill - tall, thickness)))
        x = left + width
    if length - x > 1e-9:
        boxes.append(((x, 0, 0), (length - x, height, thickness)))
    return boxes


def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def add(a, b, k=1.0): return (a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def clamp(v): return max(0.0, min(1.0, v))


def local_matrix(node):
    if "matrix" in node:
        m = node["matrix"]
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    x, y, z, w = node.get("rotation", (0, 0, 0, 1))
    s, t = node.get("scale", (1, 1, 1)), node.get("translation", (0, 0, 0))
    rot = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
           [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
           [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    return [[rot[r][c] * s[c] for c in range(3)] + [t[r]] for r in range(3)] + [[0, 0, 0, 1]]


def objects(model):
    """[(node name, positions in world space, triangles)] of the default scene; skinned meshes are left out."""
    doc, out = model.json, []
    identity = [[float(r == c) for c in range(4)] for r in range(4)]
    scenes = doc.get("scenes") or [{"nodes": list(range(len(doc.get("nodes", []))))}]
    todo = [(i, identity) for i in scenes[doc.get("scene", 0)].get("nodes", [])][::-1]
    while todo:
        i, parent = todo.pop()
        node = doc["nodes"][i]
        local = local_matrix(node)
        m = [[sum(parent[r][k] * local[k][c] for k in range(4)) for c in range(4)] for r in range(4)]
        todo += [(c, m) for c in node.get("children", [])][::-1]
        if "mesh" not in node or "skin" in node:
            continue
        pos, tris = [], []
        for prim in doc["meshes"][node["mesh"]]["primitives"]:
            mode = prim.get("mode", 4)
            if mode not in (4, 5, 6):
                continue
            points = model.accessor(prim["attributes"]["POSITION"])
            idx = ([v[0] for v in model.accessor(prim["indices"], normalize=False)] if "indices" in prim
                   else list(range(len(points))))
            base = len(pos)
            pos += [tuple(m[r][0] * p[0] + m[r][1] * p[1] + m[r][2] * p[2] + m[r][3] for r in range(3)) for p in points]
            if mode == 4:
                faces = [idx[k:k + 3] for k in range(0, len(idx) - 2, 3)]
            elif mode == 5:
                faces = [idx[k:k + 3] for k in range(len(idx) - 2)]
            else:
                faces = [(idx[0], idx[k], idx[k + 1]) for k in range(1, len(idx) - 1)]
            tris += [tuple(base + v for v in f) for f in faces]
        if tris:
            out.append((node.get("name") or "node %d" % i, pos, tris))
    return out


def weld(objs, tol):
    """One id per distinct position, across all objects."""
    cells, points, ids = {}, [], []
    for _, pos, _ in objs:
        mine = []
        for p in pos:
            c = tuple(math.floor(v / tol) for v in p)
            hit = next((j for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1)
                        for j in cells.get((c[0] + dx, c[1] + dy, c[2] + dz), ())
                        if math.dist(points[j], p) <= tol), None)
            if hit is None:
                hit = len(points)
                points.append(p)
                cells.setdefault(c, []).append(hit)
            mine.append(hit)
        ids.append(mine)
    return points, ids


def parts_of(name, tris, points):
    """Split one object into connected pieces."""
    parent = {}
    def root(v):
        while parent.setdefault(v, v) != v:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v
    for a, b, c in tris:
        parent[root(b)] = root(a)
        parent[root(c)] = root(a)
    groups = {}
    for t in tris:
        groups.setdefault(root(t[0]), []).append(tuple(points[v] for v in t))
    out = []
    for faces in groups.values():
        vs = [v for f in faces for v in f]
        out.append({"name": name, "tris": faces, "lo": tuple(map(min, zip(*vs))), "hi": tuple(map(max, zip(*vs)))})
    return out


def point_triangle(p, a, b, c):
    n = cross(sub(b, a), sub(c, a))
    nn = dot(n, n)
    if nn > 1e-18:
        q = add(p, n, -dot(sub(p, a), n) / nn)
        if all(dot(cross(sub(v, u), sub(q, u)), n) >= 0 for u, v in ((a, b), (b, c), (c, a))):
            return math.dist(p, q)
    return min(segments(p, p, a, b), segments(p, p, b, c), segments(p, p, c, a))


def segments(p1, q1, p2, q2):
    """Shortest distance between two segments."""
    d1, d2, r = sub(q1, p1), sub(q2, p2), sub(p1, p2)
    a, e, f = dot(d1, d1), dot(d2, d2), dot(d2, r)
    s = t = 0.0
    if a <= 1e-18:
        t = clamp(f / e) if e > 1e-18 else 0.0
    else:
        c = dot(d1, r)
        if e <= 1e-18:
            s = clamp(-c / a)
        else:
            b = dot(d1, d2)
            denom = a * e - b * b
            s = clamp((b * f - c * e) / denom) if denom > 1e-18 else 0.0
            t = (b * s + f) / e
            if t < 0:
                t, s = 0.0, clamp(-c / a)
            elif t > 1:
                t, s = 1.0, clamp((b - c) / a)
    return math.dist(add(p1, d1, s), add(p2, d2, t))


def pierces(p, q, tri):
    a, b, c = tri
    n = cross(sub(b, a), sub(c, a))
    d0, d1 = dot(sub(p, a), n), dot(sub(q, a), n)
    if d0 * d1 >= 0:
        return False
    x = add(p, sub(q, p), d0 / (d0 - d1))
    return all(dot(cross(sub(v, u), sub(x, u)), n) >= 0 for u, v in ((a, b), (b, c), (c, a)))


def triangles_within(s, t, reach):
    edges = lambda x: ((x[0], x[1]), (x[1], x[2]), (x[2], x[0]))
    return (any(point_triangle(p, *t) <= reach for p in s) or any(point_triangle(p, *s) <= reach for p in t)
            or any(segments(*e, *g) <= reach for e in edges(s) for g in edges(t))
            or any(pierces(*e, t) for e in edges(s)) or any(pierces(*e, s) for e in edges(t)))


def boxes_near(alo, ahi, blo, bhi, reach):
    return all(alo[k] - reach <= bhi[k] and blo[k] - reach <= ahi[k] for k in range(3))


def within(a, b, reach):
    """Do the surfaces of two parts come closer than reach?"""
    if not boxes_near(a["lo"], a["hi"], b["lo"], b["hi"], reach):
        return False
    def near(part, other):
        return [(t, tuple(map(min, zip(*t))), tuple(map(max, zip(*t)))) for t in part["tris"]
                if boxes_near(tuple(map(min, zip(*t))), tuple(map(max, zip(*t))), other["lo"], other["hi"], reach)]
    theirs = near(b, a)
    return any(boxes_near(slo, shi, tlo, thi, reach) and triangles_within(s, t, reach)
               for s, slo, shi in near(a, b) for t, tlo, thi in theirs)


def check_glb(path, ground=0.0, tol=0.002, gap=0.05, open_ok=OPEN_OK, structural=STRUCTURAL):
    objs = objects(glbtool.Model(path))
    points, ids = weld(objs, tol / 4)
    findings, parts, skipped, uses, owner = [], [], [], {}, {}
    for (name, _, tris), mine in zip(objs, ids):
        faces = [tuple(mine[v] for v in t) for t in tris]
        faces = [f for f in faces if len(set(f)) == 3]
        parts += parts_of(name, faces, points)
        meant_open = bool(open_ok and re.search(open_ok, name, re.I))
        if meant_open:
            skipped.append(name)
        for a, b, c in faces:
            for edge in ((a, b), (b, c), (c, a)):
                key = (min(edge), max(edge))
                uses[key] = uses.get(key, 0) + 1
                if not meant_open:
                    owner[key] = name
    holes = {}
    for key, n in uses.items():
        if n == 1 and key in owner:
            holes.setdefault(owner[key], []).append(key)
    for name, edges in holes.items():
        at = points[edges[0][0]]
        findings.append({"kind": "hole", "name": name, "at": [round(v, 3) for v in at],
                         "why": "%d open edges: a missing face or an unjoined seam" % len(edges)})

    held = [p["lo"][1] <= ground + tol for p in parts]
    queue = [i for i, h in enumerate(held) if h]
    while queue:
        i = queue.pop()
        for j, p in enumerate(parts):
            if not held[j] and within(parts[i], p, tol):
                held[j] = True
                queue.append(j)
    for p, h in zip(parts, held):
        if not h:
            findings.append({"kind": "floating", "name": p["name"], "at": [round(v, 3) for v in p["lo"]],
                             "why": "touches neither the ground nor anything that stands on it"})

    built = [p for p in parts if re.search(structural, p["name"], re.I)]
    for i, a in enumerate(built):
        for b in built[i + 1:]:
            if within(a, b, gap) and not within(a, b, tol):
                findings.append({"kind": "gap", "name": a["name"], "other": b["name"],
                                 "at": [round(max(a["lo"][k], b["lo"][k]), 3) for k in range(3)],
                                 "why": "slit narrower than %g m between two building parts" % gap})
    return {"objects": len(objs), "parts": len(parts), "open_on_purpose": skipped, "findings": findings}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model")
    ap.add_argument("--ground", type=float, default=0.0, help="height of the ground plane in metres")
    ap.add_argument("--tol", type=float, default=0.002, help="parts this close count as touching")
    ap.add_argument("--gap", type=float, default=0.05, help="report slits between building parts up to this")
    ap.add_argument("--open-ok", default=OPEN_OK, help="node names that may be open surfaces (regex)")
    ap.add_argument("--structural", default=STRUCTURAL, help="node names checked for slits (regex)")
    a = ap.parse_args(argv)
    report = check_glb(a.model, a.ground, a.tol, a.gap, a.open_ok, a.structural)
    print(json.dumps(report, indent=1))
    return 1 if report["findings"] else 0


if __name__ == "__main__":
    sys.exit(main())
