"""glTF 2.0 rules, checked in the order of the specification (stdlib only).

check(model) -> (errors, warnings). Errors are MUST rules, warnings are SHOULD rules.
Data supplied by an extension (Draco, quantization, KTX2, animation pointers) is not judged.
"""
import json
import math
import re
import struct

SIZE = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4, "MAT3": 9, "MAT4": 16}
ARRAYS = ("accessors animations buffers bufferViews cameras images materials meshes nodes samplers scenes "
          "skins textures extensionsUsed extensionsRequired").split()
MAX_ELEMENTS = 20_000_000          # larger accessors are not decoded

F, U8, U16, S8, S16 = (5126, False), (5121, True), (5123, True), (5120, True), (5122, True)
ATTRIBUTES = {"POSITION": (("VEC3",), (F,)), "NORMAL": (("VEC3",), (F,)), "TANGENT": (("VEC4",), (F,)),
              "TEXCOORD": (("VEC2",), (F, U8, U16)), "COLOR": (("VEC3", "VEC4"), (F, U8, U16)),
              "JOINTS": (("VEC4",), ((5121, False), (5123, False))), "WEIGHTS": (("VEC4",), (F, U8, U16))}
DELTAS = {"POSITION": (("VEC3",), (F,)), "NORMAL": (("VEC3",), (F,)), "TANGENT": (("VEC3",), (F,)),
          "TEXCOORD": (("VEC2",), (F, S8, S16, U8, U16)), "COLOR": (("VEC3", "VEC4"), (F, S8, S16, U8, U16))}
VERSION = re.compile(r"^(0|[1-9]\d{0,8})\.(0|[1-9]\d{0,8})$")


def number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def integer(v):
    return number(v) and v == int(v)


def column_major_det(m):
    a, b, c = m[0:3], m[4:7], m[8:11]
    return (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
            + a[2] * (b[0] * c[1] - b[1] * c[0]))


def decomposable(m):
    """A node matrix must be exactly translation * rotation * scale: no shear, no projection."""
    if [m[3], m[7], m[11], m[15]] != [0, 0, 0, 1]:
        return False
    cols = [m[0:3], m[4:7], m[8:11]]
    lengths = [math.sqrt(sum(x * x for x in c)) for c in cols]
    if min(lengths) == 0:
        return False
    unit = [[x / n for x in c] for c, n in zip(cols, lengths)]
    skew = max(abs(sum(a * b for a, b in zip(unit[i], unit[j]))) for i, j in ((0, 1), (0, 2), (1, 2)))
    return skew < 1e-4


class Checker:
    def __init__(self, model):
        self.m, self.j = model, model.json
        self.errors, self.warnings = [], []
        self.data, self.kinds = {}, {}
        used = self.j.get("extensionsUsed") if isinstance(self.j, dict) else None
        self.used = set(x for x in used if isinstance(x, str)) if isinstance(used, list) else set()

    def error(self, where, text):
        if len(self.errors) < 200:
            self.errors.append("%s: %s" % (where, text))

    def warn(self, where, text):
        if len(self.warnings) < 100:
            self.warnings.append("%s: %s" % (where, text))

    def list(self, name):
        v = self.j.get(name, [])
        return v if isinstance(v, list) else []

    def ref(self, value, name, where):
        """An index into a top-level array. Returns the object, or None after reporting."""
        items = self.list(name)
        if not integer(value) or not 0 <= value < len(items) or not isinstance(items[int(value)], dict):
            self.error(where, "index %r does not point into %s" % (value, name))
            return None
        return items[int(value)]

    def numbers(self, obj, key, where, length=None, low=None, high=None):
        if key not in obj:
            return
        v = obj[key]
        values = v if length else [v]
        if (length and (not isinstance(v, list) or len(v) != length)) or not all(number(x) for x in values):
            self.error(where + "." + key, "expected %s" % ("%d numbers" % length if length else "a number"))
        elif any((low is not None and x < low) or (high is not None and x > high) for x in values):
            self.error(where + "." + key, "out of range %s..%s" % (low, "" if high is None else high))

    def enum(self, obj, key, where, allowed):
        if key in obj and obj[key] not in allowed:
            self.error(where + "." + key, "%r is not one of %s" % (obj[key], list(allowed)))

    # ---- document ---------------------------------------------------------------
    def document(self):
        asset = self.j.get("asset")
        version = asset.get("version") if isinstance(asset, dict) else None
        if not isinstance(version, str) or not VERSION.match(version) or not version.startswith("2."):
            self.error("asset.version", "must be a 2.x version string, got %r" % version)
        elif "minVersion" in asset:
            low = asset["minVersion"]
            if not isinstance(low, str) or not VERSION.match(low) or \
                    tuple(map(int, low.split("."))) > tuple(map(int, version.split("."))):
                self.error("asset.minVersion", "must be a version not above asset.version")
        for name in ARRAYS:
            if name in self.j and (not isinstance(self.j[name], list) or not self.j[name]):
                self.error(name, "must not be empty (omit the property instead)")
        for name in ("extensionsUsed", "extensionsRequired"):
            v = [x for x in self.list(name) if isinstance(x, str)]
            if len(v) != len(set(v)):
                self.error(name, "entries must be unique")
        for name in self.list("extensionsRequired"):
            if name not in self.used:
                self.error("extensionsRequired", "%s is required but not listed in extensionsUsed" % name)
        stack = [(self.j, "")]
        while stack:
            obj, where = stack.pop()
            if isinstance(obj, list):
                stack += [(x, "%s[%d]" % (where, i)) for i, x in enumerate(obj) if isinstance(x, (dict, list))]
                continue
            ext = obj.get("extensions")
            if isinstance(ext, dict):
                for name in ext:
                    if name not in self.used:
                        self.error(where or "root", "extension %s is not listed in extensionsUsed" % name)
            stack += [(v, (where + "." if where else "") + k) for k, v in obj.items()
                      if isinstance(v, (dict, list)) and k not in ("extras", "extensions")]

    # ---- buffers, views, accessors ----------------------------------------------
    def buffers(self):
        for i, b in enumerate(self.list("buffers")):
            where = "buffers[%d]" % i
            if not integer(b.get("byteLength")) or b["byteLength"] < 1:
                self.error(where, "byteLength must be at least 1")
                continue
            uri = b.get("uri")
            if isinstance(uri, str) and uri.startswith("data:") and \
                    uri[5:].split(";")[0].split(",")[0] not in ("application/octet-stream", "application/gltf-buffer"):
                self.error(where, "a buffer data URI needs media type application/octet-stream or application/gltf-buffer")
            if uri is None and not (i == 0 and self.m.bin is not None):
                if not b.get("extensions"):
                    self.error(where, "has no data: no uri and no GLB BIN chunk")
                continue
            try:
                self.m.buffer(i)
            except (ValueError, OSError) as e:
                self.error(where, str(e))
        for i, v in enumerate(self.list("bufferViews")):
            where = "bufferViews[%d]" % i
            buf = self.ref(v.get("buffer"), "buffers", where)
            offset, length = v.get("byteOffset", 0), v.get("byteLength")
            if not integer(offset) or offset < 0 or not integer(length) or length < 1:
                self.error(where, "byteOffset must be >= 0 and byteLength >= 1")
            elif buf and integer(buf.get("byteLength")) and offset + length > buf["byteLength"]:
                self.error(where, "runs past the end of its buffer")
            stride = v.get("byteStride")
            if stride is not None and (not integer(stride) or not 4 <= stride <= 252 or stride % 4
                                       or (integer(length) and stride > length)):
                self.error(where, "byteStride must be a multiple of 4 in 4..252 and not above byteLength")
            self.enum(v, "target", where, (34962, 34963))

    def accessors(self):
        for i, a in enumerate(self.list("accessors")):
            where = "accessors[%d]" % i
            ctype, kind, count = a.get("componentType"), a.get("type"), a.get("count")
            if ctype not in SIZE or kind not in NCOMP or not integer(count) or count < 1:
                self.error(where, "needs a valid componentType, type and count >= 1")
                continue
            size, n = SIZE[ctype], NCOMP[kind]
            if a.get("normalized") and ctype in (5125, 5126):
                self.error(where, "normalized is not allowed for 32-bit components")
            rows = {"MAT2": 2, "MAT3": 3, "MAT4": 4}.get(kind)
            element = rows * ((rows * size + 3) & ~3) if rows else n * size
            offset = a.get("byteOffset", 0)
            if "bufferView" in a:
                view = self.ref(a["bufferView"], "bufferViews", where)
                if view is None:
                    continue
                stride = view.get("byteStride") or element
                if offset % size or view.get("byteOffset", 0) % size:
                    self.error(where, "byteOffset must be a multiple of %d (the component size)" % size)
                if stride < element or stride % size:
                    self.error(where, "byteStride %d is too small or unaligned for this element" % stride)
                if offset + (count - 1) * stride + element > view.get("byteLength", 0):
                    self.error(where, "reads past its bufferView")
                    continue
            elif "byteOffset" in a:
                self.error(where, "byteOffset needs a bufferView")
            if "sparse" in a and not self.sparse(a, where, size):
                continue
            for key in ("min", "max"):
                if key in a and (not isinstance(a[key], list) or len(a[key]) != n or not all(map(number, a[key]))):
                    self.error(where, "%s needs %d numbers" % (key, n))
            if count * n > MAX_ELEMENTS:
                self.error(where, "count %d is too large to decode" % count)
                continue
            if "bufferView" not in a and "sparse" not in a:
                continue                                  # zeros, or supplied by an extension
            try:
                values = self.m.accessor(i, normalize=False)
            except (ValueError, KeyError, IndexError, TypeError, struct.error) as e:
                self.error(where, str(e))
                continue
            if ctype == 5126 and any(not math.isfinite(c) for v in values for c in v):
                self.error(where, "contains NaN or Inf")
                continue
            self.data[i] = values
            for key, pick in (("min", min), ("max", max)):
                if isinstance(a.get(key), list) and len(a[key]) == n and all(map(number, a[key])):
                    want = [pick(c) for c in zip(*values)]
                    have = a[key]
                    if ctype == 5126:                     # compare as float32
                        have = [struct.unpack("f", struct.pack("f", max(-3.4e38, min(3.4e38, x))))[0] for x in have]
                    if have != want:
                        self.error(where, "%s does not match the data: %s, data has %s" % (key, a[key], want))

    def sparse(self, a, where, size):
        sp = a["sparse"]
        try:
            count, ix, vx = sp["count"], sp["indices"], sp["values"]
            if not integer(count) or not 1 <= count <= a["count"]:
                self.error(where + ".sparse", "count must be in 1..accessor.count")
                return False
            if ix["componentType"] not in (5121, 5123, 5125):
                self.error(where + ".sparse", "indices must be unsigned integers")
                return False
            for part, width in ((ix, SIZE[ix["componentType"]]), (vx, size)):
                view = self.ref(part["bufferView"], "bufferViews", where + ".sparse")
                if view is None:
                    return False
                if "byteStride" in view or "target" in view:
                    self.error(where + ".sparse", "its bufferViews must not have byteStride or target")
                if (part.get("byteOffset", 0) + view.get("byteOffset", 0)) % width:
                    self.error(where + ".sparse", "byteOffset is not aligned to %d" % width)
            idx = [r[0] for r in self.m._elements(ix["bufferView"], ix.get("byteOffset", 0), count,
                                                  ix["componentType"], "SCALAR")]
            if any(b <= a_ for a_, b in zip(idx, idx[1:])) or idx[-1] >= a["count"]:
                self.error(where + ".sparse", "indices must strictly increase and stay below accessor.count")
                return False
        except (KeyError, ValueError, TypeError, struct.error) as e:
            self.error(where + ".sparse", "unreadable: %s" % e)
            return False
        return True

    def use(self, index, kind, where):
        """Remember what each bufferView carries; vertex, index and matrix data must not share one."""
        a = self.ref(index, "accessors", where)
        if a is not None and integer(a.get("bufferView")):
            self.kinds.setdefault(int(a["bufferView"]), {}).setdefault(kind, set()).add(int(index))
        return a

    def view_usage(self):
        for a in self.list("accessors"):
            v = a.get("bufferView")
            if integer(v) and int(v) not in self.kinds:
                self.kinds[int(v)] = {}
        for img in self.list("images"):
            if integer(img.get("bufferView")):
                self.kinds.setdefault(int(img["bufferView"]), {}).setdefault("image", set()).add(-1)
        in_use = {int(a["bufferView"]) for a in self.list("accessors") if integer(a.get("bufferView"))}
        for i, v in enumerate(self.list("bufferViews")):
            where, kinds = "bufferViews[%d]" % i, self.kinds.get(i, {})
            if len(kinds) > 1 or ("image" in kinds and i in in_use):
                self.error(where, "holds more than one kind of data (%s)" % ", ".join(sorted(kinds)))
            if "target" in v and not set(kinds) & {"vertex", "index"}:
                self.error(where, "target is only for vertex and index data")
            elif "target" in v and len(kinds) == 1:
                if v["target"] != (34963 if "index" in kinds else 34962):
                    self.error(where, "target does not match how the data is used")
            if "byteStride" in v and "vertex" not in kinds:
                self.error(where, "byteStride is only for vertex attributes")
            if "byteStride" not in v and len(kinds.get("vertex", ())) > 1:
                self.error(where, "several vertex attributes share it, so it needs byteStride")

    # ---- scene graph --------------------------------------------------------------
    def nodes(self):
        nodes, parent = self.list("nodes"), {}
        for i, n in enumerate(nodes):
            where = "nodes[%d]" % i
            children = n.get("children", [])
            if "children" in n and (not isinstance(children, list) or not children):
                self.error(where, "children must be a non-empty array")
                children = []
            for c in children:
                if self.ref(c, "nodes", where + ".children") is None:
                    continue
                if c in parent:
                    self.error(where, "node %d has two parents or is listed twice" % c)
                parent[c] = i
            self.numbers(n, "translation", where, 3)
            self.numbers(n, "scale", where, 3)
            self.numbers(n, "rotation", where, 4, -1, 1.000001)
            q = n.get("rotation")
            if isinstance(q, list) and len(q) == 4 and all(map(number, q)) and abs(math.hypot(*q) - 1) > 1e-3:
                self.error(where, "rotation must be a unit quaternion")
            if "matrix" in n:
                self.numbers(n, "matrix", where, 16)
                if any(k in n for k in ("translation", "rotation", "scale")):
                    self.error(where, "has both matrix and translation/rotation/scale")
                m = n["matrix"]
                if isinstance(m, list) and len(m) == 16 and all(map(number, m)) and not decomposable(m):
                    self.error(where, "matrix cannot be split into translation, rotation and scale")
            if "camera" in n:
                self.ref(n["camera"], "cameras", where)
            mesh = self.ref(n["mesh"], "meshes", where) if "mesh" in n else None
            if "weights" in n:
                have = self.morph_count(mesh) if mesh else 0
                if not isinstance(n["weights"], list) or len(n["weights"]) != have:
                    self.error(where, "weights: expected %d (the mesh's morph targets)" % have)
            if "skin" in n:
                self.ref(n["skin"], "skins", where)
                if "mesh" not in n:
                    self.error(where, "skin needs a mesh on the same node")
                elif mesh:
                    for p in mesh.get("primitives", []):
                        if not {"JOINTS_0", "WEIGHTS_0"} <= set(p.get("attributes", {})):
                            self.error(where, "skinned mesh primitives need JOINTS_0 and WEIGHTS_0")
        self.parent = parent
        done = set()
        for start in parent:
            path, k = set(), start
            while k in parent and k not in path and k not in done:
                path.add(k)
                k = parent[k]
            if k in path:
                self.error("nodes[%d]" % k, "the node hierarchy has a cycle")
                break
            done |= path
        for i, s in enumerate(self.list("scenes")):
            where, roots = "scenes[%d]" % i, s.get("nodes", [])
            if "nodes" in s and (not isinstance(roots, list) or not roots or len(set(map(str, roots))) != len(roots)):
                self.error(where, "nodes must be a non-empty array of unique indices")
                continue
            for r in roots:
                if self.ref(r, "nodes", where) is not None and r in parent:
                    self.error(where, "node %d is a child, so it cannot be a root node" % r)
        if "scene" in self.j:
            self.ref(self.j["scene"], "scenes", "scene")

    def ancestors(self, i):
        chain = [i]
        while i in self.parent and self.parent[i] not in chain:
            i = self.parent[i]
            chain.append(i)
        return chain

    def morph_count(self, mesh):
        for p in mesh.get("primitives", []):
            if isinstance(p, dict) and isinstance(p.get("targets"), list):
                return len(p["targets"])
        return 0

    # ---- meshes -------------------------------------------------------------------
    def attribute(self, name, index, table, where):
        base, _, number_part = name.rpartition("_")
        if base in ("TEXCOORD", "COLOR", "JOINTS", "WEIGHTS"):
            if not re.match(r"^(0|[1-9]\d{0,8})$", number_part):
                self.error(where, "%s is not a valid set index" % name)
                return None
        else:
            base = name
        a = self.use(index, "vertex", where + "." + name)
        if a is None:
            return None
        if base not in table:
            if not (name.startswith("_") or (":" in name and name.split(":")[0] in self.used)):
                self.error(where, "%s is not a defined attribute (custom ones start with _)" % name)
            return a
        types, components = table[base]
        pair = (a.get("componentType"), bool(a.get("normalized")))
        if "KHR_mesh_quantization" in self.used and base in ("POSITION", "NORMAL", "TANGENT", "TEXCOORD"):
            components = components + (pair,)
        if a.get("type") not in types:
            self.error(where + "." + name, "type %s, must be %s" % (a.get("type"), " or ".join(types)))
        elif pair not in components:
            self.error(where + "." + name, "componentType %s with normalized=%s is not allowed" % pair)
        if base == "POSITION" and not ("min" in a and "max" in a):
            self.error(where, "POSITION needs min and max")
        if a.get("byteOffset", 0) % 4:
            self.error(where + "." + name, "vertex attribute byteOffset must be a multiple of 4")
        view = self.list("bufferViews")
        if integer(a.get("bufferView")) and 0 <= a["bufferView"] < len(view) and SIZE.get(a.get("componentType")) != 4 \
                and a.get("type") in NCOMP and NCOMP[a["type"]] * SIZE.get(a.get("componentType"), 4) % 4 \
                and "byteStride" not in view[int(a["bufferView"])]:
            self.error(where + "." + name, "elements must start on a multiple of 4: give the bufferView a byteStride")
        return a

    def meshes(self):
        draco = "KHR_draco_mesh_compression" in self.used
        for mi, mesh in enumerate(self.list("meshes")):
            prims = mesh.get("primitives")
            if not isinstance(prims, list) or not prims:
                self.error("meshes[%d]" % mi, "needs at least one primitive")
                continue
            targets = self.morph_count(mesh)
            if "weights" in mesh and (not isinstance(mesh["weights"], list) or len(mesh["weights"]) != targets):
                self.error("meshes[%d]" % mi, "weights: expected %d (one per morph target)" % targets)
            for pi, p in enumerate(prims):
                self.primitive(p, "meshes[%d].primitives[%d]" % (mi, pi), targets, draco)

    def primitive(self, p, where, targets, draco):
        attrs = p.get("attributes")
        if not isinstance(attrs, dict) or not attrs:
            self.error(where, "needs attributes")
            return
        mode = p.get("mode", 4)
        self.enum(p, "mode", where, range(7))
        found, counts = {}, set()
        for name, index in attrs.items():
            a = self.attribute(name, index, ATTRIBUTES, where)
            if a is not None:
                found[name] = int(index)
                counts.add(a.get("count"))
        if len(counts) > 1:
            self.error(where, "attribute counts differ: %s" % sorted(map(str, counts)))
        count = min((c for c in counts if integer(c)), default=0)
        for base in ("TEXCOORD", "COLOR", "JOINTS", "WEIGHTS"):
            sets = sorted(int(n[len(base) + 1:]) for n in attrs
                          if re.match(r"^%s_(0|[1-9]\d{0,8})$" % base, n))
            for k, s in enumerate(sets):
                if s != k:
                    self.error(where, "%s_%d is present but there is no %s_%d before it" % (base, s, base, s - 1))
                    break
        if "TANGENT" in attrs and "NORMAL" not in attrs:
            self.warn(where, "TANGENT without NORMAL is ignored")
        self.values(found, where)
        vertices = count
        if "indices" in p:
            a = self.use(p["indices"], "index", where + ".indices")
            if a is not None:
                vertices = a.get("count", 0)
                if a.get("type") != "SCALAR" or a.get("componentType") not in (5121, 5123, 5125) or a.get("normalized"):
                    self.error(where + ".indices", "must be unsigned SCALAR, not normalized")
                elif int(p["indices"]) in self.data:
                    values = [r[0] for r in self.data[int(p["indices"])]]
                    top = max(values)
                    if top == 2 ** (8 * SIZE[a["componentType"]]) - 1:
                        self.error(where + ".indices", "uses the highest value of its type (reserved for restart)")
                    if count and top >= count:
                        self.error(where + ".indices", "index %d is out of range (%d vertices)" % (top, count))
                    if mode == 4 and len(values) % 3 == 0:
                        flat = sum(len({values[k], values[k + 1], values[k + 2]}) < 3 for k in range(0, len(values), 3))
                        if flat:
                            self.warn(where, "%d degenerate triangles" % flat)
        if integer(vertices) and not (draco and not vertices):
            if mode == 4 and vertices % 3:
                self.error(where, "%d vertices: triangles need a count divisible by 3" % vertices)
            elif mode == 1 and vertices % 2:
                self.error(where, "%d vertices: lines need a count divisible by 2" % vertices)
            elif vertices < {0: 1, 2: 2, 3: 2, 5: 3, 6: 3}.get(mode, 1):
                self.error(where, "too few vertices for mode %s" % mode)
        if "material" in p:
            material = self.ref(p["material"], "materials", where)
            for info, _ in self.texture_slots(material or {}):
                uv = "TEXCOORD_%s" % info.get("texCoord", 0)
                if uv not in attrs:
                    self.error(where, "material %d needs %s" % (p["material"], uv))
        if "targets" in p:
            self.morph_targets(p, attrs, where, targets, count)

    def morph_targets(self, p, attrs, where, targets, count):
        if not isinstance(p["targets"], list) or len(p["targets"]) != targets or not targets:
            self.error(where, "every primitive with morph targets needs the same number of them")
            return
        for ti, t in enumerate(p["targets"]):
            here = "%s.targets[%d]" % (where, ti)
            for name, index in t.items():
                a = self.attribute(name, index, DELTAS, here)
                if a is None:
                    continue
                if name not in attrs:
                    self.error(here, "%s is not an attribute of the primitive" % name)
                if count and a.get("count") != count:
                    self.error(here, "%s count differs from the base attributes" % name)

    def values(self, found, where):
        """Rules about the numbers inside the vertex attributes."""
        t = found.get("TANGENT")
        if t in self.data and len(self.data[t][0]) == 4 and self.list("accessors")[t].get("componentType") == 5126:
            if any(abs(abs(v[3]) - 1) > 1e-6 for v in self.data[t]):
                self.error(where + ".TANGENT", "TANGENT w must be 1 or -1")
        c = found.get("COLOR_0")
        if c in self.data and self.list("accessors")[c].get("componentType") == 5126:
            if any(x < 0 or x > 1 for v in self.data[c] for x in v):
                self.error(where + ".COLOR_0", "COLOR_0 must stay in 0..1")
        sets = 0
        while "JOINTS_%d" % sets in found and "WEIGHTS_%d" % sets in found:
            sets += 1
        names = {n.rsplit("_", 1)[0] + "|" + n.rsplit("_", 1)[1] for n in found if n.startswith(("JOINTS_", "WEIGHTS_"))}
        if any("JOINTS|" + n.split("|")[1] not in names or "WEIGHTS|" + n.split("|")[1] not in names for n in names):
            self.error(where, "JOINTS_n and WEIGHTS_n come in pairs")
        weights = [found["WEIGHTS_%d" % k] for k in range(sets)]
        joints = [found["JOINTS_%d" % k] for k in range(sets)]
        if not sets or not all(k in self.data for k in weights + joints):
            return
        scale = [{5121: 257, 5123: 1}.get(self.list("accessors")[k].get("componentType")) for k in weights]
        exact = all(scale)
        off = negative = repeated = 0
        for v in range(min(len(self.data[k]) for k in weights + joints)):
            w = [x * (s if exact else 1) for k, s in zip(weights, scale) for x in self.data[k][v]]
            if not exact:
                w = [x / 255 if s == 257 else x / 65535 if s == 1 else x for x, s in
                     zip(w, [s for s in scale for _ in range(4)])]
            j = [x for k in joints for x in self.data[k][v]]
            negative += any(x < 0 for x in w)
            used = [n for n, x in zip(j, w) if x > 0]
            repeated += len(used) != len(set(used))
            if exact:
                off += sum(w) != 65535
            else:
                off += abs(sum(w) - 1) > 2e-7 * max(len(used), 1)
        if negative:
            self.error(where, "%d vertices have a negative weight" % negative)
        if repeated:
            self.error(where, "%d vertices name the same joint twice" % repeated)
        if off:
            (self.error if exact else self.warn)(where, "%d vertices have weights that do not sum to 1" % off)

    # ---- materials, textures, cameras ---------------------------------------------
    def texture_slots(self, material):
        """Every textureInfo of a material with whether it holds sRGB colour."""
        out = []
        pbr = material.get("pbrMetallicRoughness", {})
        for owner, key, srgb in ((pbr, "baseColorTexture", True), (pbr, "metallicRoughnessTexture", False),
                                 (material, "normalTexture", False), (material, "occlusionTexture", False),
                                 (material, "emissiveTexture", True)):
            if isinstance(owner, dict) and isinstance(owner.get(key), dict):
                out.append((owner[key], srgb))
        return out

    def materials(self):
        encodings = {}
        for i, m in enumerate(self.list("materials")):
            where = "materials[%d]" % i
            pbr = m.get("pbrMetallicRoughness", {})
            self.numbers(pbr, "baseColorFactor", where, 4, 0, 1)
            self.numbers(pbr, "metallicFactor", where, None, 0, 1)
            self.numbers(pbr, "roughnessFactor", where, None, 0, 1)
            self.numbers(m, "emissiveFactor", where, 3, 0, 1)
            self.numbers(m, "alphaCutoff", where, None, 0)
            self.enum(m, "alphaMode", where, ("OPAQUE", "MASK", "BLEND"))
            if isinstance(m.get("normalTexture"), dict):
                self.numbers(m["normalTexture"], "scale", where + ".normalTexture")
            if isinstance(m.get("occlusionTexture"), dict):
                self.numbers(m["occlusionTexture"], "strength", where + ".occlusionTexture", None, 0, 1)
            for info, srgb in self.texture_slots(m):
                if self.ref(info.get("index"), "textures", where) is not None:
                    encodings.setdefault(info["index"], set()).add(srgb)
        for index, seen in encodings.items():
            if len(seen) > 1:
                self.warn("textures[%d]" % index, "used both as sRGB colour and as linear data")
        for i, t in enumerate(self.list("textures")):
            where = "textures[%d]" % i
            if "source" in t:
                self.ref(t["source"], "images", where)
            elif not t.get("extensions"):
                self.warn(where, "has no source image")
            if "sampler" in t:
                self.ref(t["sampler"], "samplers", where)
        for i, s in enumerate(self.list("samplers")):
            where = "samplers[%d]" % i
            self.enum(s, "magFilter", where, (9728, 9729))
            self.enum(s, "minFilter", where, (9728, 9729, 9984, 9985, 9986, 9987))
            self.enum(s, "wrapS", where, (10497, 33071, 33648))
            self.enum(s, "wrapT", where, (10497, 33071, 33648))
        for i, img in enumerate(self.list("images")):
            self.image(img, "images[%d]" % i)

    def image(self, img, where):
        if ("uri" in img) == ("bufferView" in img):
            self.error(where, "needs exactly one of uri and bufferView")
            return
        mime = img.get("mimeType")
        extra = {"EXT_texture_webp": "image/webp", "EXT_texture_avif": "image/avif",
                 "KHR_texture_basisu": "image/ktx2"}
        allowed = ["image/png", "image/jpeg"] + [m for e, m in extra.items() if e in self.used]
        if "bufferView" in img and mime is None:
            self.error(where, "mimeType is required with bufferView")
        if mime is not None and mime not in allowed:
            self.error(where, "mimeType %r needs an extension or is not supported" % mime)
        try:
            if "bufferView" in img:
                if self.ref(img["bufferView"], "bufferViews", where) is None:
                    return
                blob = self.m.view(img["bufferView"])
            else:
                blob = self.m.read_uri(img["uri"])
        except (ValueError, OSError, KeyError, TypeError) as e:
            self.error(where, str(e))
            return
        actual = ("image/png" if blob[:8] == b"\x89PNG\r\n\x1a\n" else "image/jpeg" if blob[:3] == b"\xff\xd8\xff"
                  else "image/webp" if blob[8:12] == b"WEBP" else "image/ktx2" if blob[1:7] == b"KTX 20" else None)
        uri = img.get("uri", "")
        declared = mime or (uri[5:].split(";")[0].split(",")[0] if uri.startswith("data:") else None)
        if declared and actual and declared != actual:
            self.error(where, "media type %s does not match its data (%s)" % (declared, actual))
        elif actual not in allowed:
            self.error(where, "not a PNG or JPEG image (nor a format an extension in use allows)")

    def cameras(self):
        for i, c in enumerate(self.list("cameras")):
            where, kind = "cameras[%d]" % i, c.get("type")
            if kind not in ("perspective", "orthographic") or not isinstance(c.get(kind), dict):
                self.error(where, "type must be perspective or orthographic, with the matching object")
                continue
            p = c[kind]
            need = ("yfov", "znear") if kind == "perspective" else ("xmag", "ymag", "znear", "zfar")
            if any(not number(p.get(k)) for k in need) or any(k in p and not number(p[k]) for k in ("zfar", "aspectRatio")):
                self.error(where, "%s needs numeric %s" % (kind, ", ".join(need)))
                continue
            if kind == "perspective":
                if p["yfov"] <= 0 or p["znear"] <= 0 or p.get("aspectRatio", 1) <= 0:
                    self.error(where, "yfov, znear and aspectRatio must be above 0")
                if p["yfov"] >= math.pi:
                    self.warn(where, "yfov should be below pi radians (are these degrees?)")
            else:
                if p["xmag"] == 0 or p["ymag"] == 0 or p["znear"] < 0:
                    self.error(where, "xmag and ymag must not be 0, znear must be >= 0")
                if p["xmag"] < 0 or p["ymag"] < 0:
                    self.warn(where, "xmag and ymag should be positive")
            if "zfar" in p and (p["zfar"] <= 0 or p["zfar"] <= p["znear"]):
                self.error(where, "zfar must be greater than znear")

    # ---- animations and skins -----------------------------------------------------
    def animations(self):
        outputs = {"translation": ("VEC3", (F,)), "scale": ("VEC3", (F,)),
                   "rotation": ("VEC4", (F, S8, U8, S16, U16)), "weights": ("SCALAR", (F, S8, U8, S16, U16))}
        for i, anim in enumerate(self.list("animations")):
            where = "animations[%d]" % i
            samplers, channels = anim.get("samplers"), anim.get("channels")
            if not isinstance(samplers, list) or not samplers or not isinstance(channels, list) or not channels:
                self.error(where, "needs samplers and channels")
                continue
            keys = {}
            for si, s in enumerate(samplers):
                here = "%s.samplers[%d]" % (where, si)
                self.enum(s, "interpolation", here, ("LINEAR", "STEP", "CUBICSPLINE"))
                inp, out = self.use(s.get("input"), "animation", here), self.use(s.get("output"), "animation", here)
                if inp is None or out is None:
                    continue
                if inp.get("type") != "SCALAR" or inp.get("componentType") != 5126:
                    self.error(here, "input must be float SCALAR seconds")
                    continue
                if not ("min" in inp and "max" in inp):
                    self.error(here, "input needs min and max")
                keys[si] = inp.get("count")
                if s.get("interpolation") == "CUBICSPLINE" and keys[si] < 2:
                    self.error(here, "CUBICSPLINE needs at least 2 keys")
                times = [r[0] for r in self.data.get(int(s["input"]), [])]
                if times and (times[0] < 0 or any(b <= a for a, b in zip(times, times[1:]))):
                    self.error(here, "times must start at 0 or later and strictly increase")
            targets = set()
            for ci, c in enumerate(channels):
                here = "%s.channels[%d]" % (where, ci)
                target, si = c.get("target"), c.get("sampler")
                if not integer(si) or not 0 <= si < len(samplers) or not isinstance(target, dict):
                    self.error(here, "needs a sampler index and a target")
                    continue
                path = target.get("path")
                if path == "pointer" and "KHR_animation_pointer" in self.used:
                    continue
                if path not in outputs:
                    self.error(here, "path %r is not translation, rotation, scale or weights" % path)
                    continue
                if "node" not in target:
                    continue                              # ignored unless an extension supplies a target
                node = self.ref(target["node"], "nodes", here)
                if node is None:
                    continue
                if (target["node"], path) in targets:
                    self.error(here, "two channels of one animation have the same target")
                targets.add((target["node"], path))
                width = 1
                if path == "weights":
                    meshes = self.list("meshes")
                    mesh = node.get("mesh")
                    width = self.morph_count(meshes[mesh]) if integer(mesh) and 0 <= mesh < len(meshes) else 0
                    if not width:
                        self.error(here, "weights needs a node whose mesh has morph targets")
                        continue
                elif "matrix" in node:
                    self.error(here, "node %d has a matrix, so it cannot be animated" % target["node"])
                if si not in keys:
                    continue
                s = samplers[int(si)]
                out = self.list("accessors")[int(s["output"])]
                kind, components = outputs[path]
                pair = (out.get("componentType"), bool(out.get("normalized")))
                if out.get("type") != kind or pair not in components:
                    self.error(here, "output type %s/%s does not fit %s" % (out.get("type"), out.get("componentType"), path))
                    continue
                cubic = s.get("interpolation") == "CUBICSPLINE"
                need = keys[si] * width * (3 if cubic else 1)
                if out.get("count") != need:
                    self.error(here, "output has %s elements, %d needed" % (out.get("count"), need))
                elif path == "rotation" and int(s["output"]) in self.data:
                    values = self.data[int(s["output"])]
                    values = values[1::3] if cubic else values
                    div = {5120: 127, 5121: 255, 5122: 32767, 5123: 65535}.get(pair[0], 1)
                    tolerance = 0.02 if div == 127 else 0.01
                    if any(abs(math.hypot(*(max(x / div, -1) for x in v)) - 1) > tolerance for v in values):
                        self.error(here, "rotation keys must be unit quaternions")

    def skins(self):
        for i, skin in enumerate(self.list("skins")):
            where, joints = "skins[%d]" % i, skin.get("joints")
            if not isinstance(joints, list) or not joints:
                self.error(where, "needs joints")
                continue
            valid = [j for j in joints if self.ref(j, "nodes", where + ".joints") is not None]
            if len(set(valid)) != len(valid):
                self.error(where, "joints: entries must be unique")
            chains = [self.ancestors(int(j)) for j in valid]
            common = set(chains[0]).intersection(*chains) if chains else set()
            if chains and not common:
                self.error(where, "joints have no common root node")
            if "skeleton" in skin and self.ref(skin["skeleton"], "nodes", where) is not None and chains \
                    and skin["skeleton"] not in common:
                self.error(where, "skeleton must be a common ancestor of all joints")
            if "inverseBindMatrices" in skin:
                a = self.use(skin["inverseBindMatrices"], "inverseBindMatrices", where)
                if a is not None:
                    if a.get("type") != "MAT4" or a.get("componentType") != 5126 or a.get("count", 0) < len(joints):
                        self.error(where, "inverseBindMatrices must be float MAT4, one per joint")
                    else:
                        rows = self.data.get(int(skin["inverseBindMatrices"]), [])
                        if any(abs(m[3]) + abs(m[7]) + abs(m[11]) + abs(m[15] - 1) > 1e-6 for m in rows[:len(joints)]):
                            self.error(where, "inverse bind matrices need the fourth row 0 0 0 1")
        nodes, meshes = self.list("nodes"), self.list("meshes")
        for i, n in enumerate(nodes):
            skins = self.list("skins")
            if not (integer(n.get("skin")) and 0 <= n["skin"] < len(skins) and integer(n.get("mesh"))
                    and 0 <= n["mesh"] < len(meshes)):
                continue
            total = len(skins[int(n["skin"])].get("joints", []))
            for p in meshes[int(n["mesh"])].get("primitives", []):
                for name, k in p.get("attributes", {}).items():
                    if name.startswith("JOINTS_") and integer(k) and int(k) in self.data:
                        top = max(max(v) for v in self.data[int(k)])
                        if top >= total:
                            self.error("nodes[%d]" % i, "joint %d is outside the skin's %d joints" % (top, total))

    def run(self):
        if not isinstance(self.j, dict):
            return ["root: the glTF JSON must be an object"], []
        for name in ARRAYS[:13]:
            if any(not isinstance(x, dict) for x in self.list(name)):
                return ["%s: every entry must be an object" % name], []
        for name in duplicate_keys(self.m.text):
            self.warn("JSON", "the name %r appears twice in one object" % name)
        for part in (self.document, self.buffers, self.accessors, self.nodes, self.materials, self.meshes,
                     self.cameras, self.animations, self.skins, self.view_usage):
            try:
                part()
            except Exception as e:  # noqa: BLE001  a hostile file must give a report, not a traceback
                self.error(part.__name__, "malformed data (%s: %s)" % (type(e).__name__, str(e)[:120]))
        return self.errors, self.warnings


def check(model):
    return Checker(model).run()


def duplicate_keys(text):
    """Names that appear twice in one JSON object; loaders keep the last one."""
    found = []

    def pairs(items):
        keys = [k for k, _ in items]
        found.extend(sorted({k for k in keys if keys.count(k) > 1}))
        return dict(items)

    json.loads(text, object_pairs_hook=pairs)
    return found
