#!/usr/bin/env python3
"""selftest.py: one valid asset, then one broken copy per glTF 2.0 rule that `check` must report."""
import copy, json, os, struct, sys, tempfile, zlib
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import glbtool



def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


PNG = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(b"\0\xff\xff\xff\xff")) + chunk(b"IEND", b""))


def valid():
    """A skinned, morphed, textured, animated triangle that breaks no rule."""
    blob, views, accessors = bytearray(), [], []

    def view(data, **extra):
        while len(blob) % 4:
            blob.append(0)
        views.append(dict({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)}, **extra))
        blob.extend(data)
        return len(views) - 1

    def acc(code, ctype, kind, rows, bounds=False, **extra):
        flat = [c for r in rows for c in r]
        target = extra.pop("target", None)
        a = dict({"bufferView": view(struct.pack("<%d%s" % (len(flat), code), *flat), **({"target": target} if target else {})),
                  "componentType": ctype, "count": len(rows), "type": kind}, **extra)
        if bounds:
            a["min"] = [min(c) for c in zip(*rows)]
            a["max"] = [max(c) for c in zip(*rows)]
        accessors.append(a)
        return len(accessors) - 1

    attrs = {
        "POSITION": acc("f", 5126, "VEC3", [(0, 0, 0), (1, 0, 0), (0, 1, 0)], True, target=34962),
        "NORMAL": acc("f", 5126, "VEC3", [(0, 0, 1)] * 3, target=34962),
        "TANGENT": acc("f", 5126, "VEC4", [(1, 0, 0, 1)] * 3, target=34962),
        "TEXCOORD_0": acc("f", 5126, "VEC2", [(0, 0), (1, 0), (0, 1)], target=34962),
        "COLOR_0": acc("f", 5126, "VEC4", [(1, 1, 1, 1)] * 3, target=34962),
        "JOINTS_0": acc("B", 5121, "VEC4", [(0, 1, 0, 0)] * 3, target=34962),
        "WEIGHTS_0": acc("f", 5126, "VEC4", [(0.5, 0.5, 0, 0)] * 3, target=34962),
    }
    indices = acc("H", 5123, "SCALAR", [(0,), (1,), (2,)], target=34963)
    delta = acc("f", 5126, "VEC3", [(0, 0, 1)] * 3, True, target=34962)
    ident = (1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1)
    ibm = acc("f", 5126, "MAT4", [ident, ident])
    times = acc("f", 5126, "SCALAR", [(0,), (1,)], True)
    quats = acc("f", 5126, "VEC4", [(0, 0, 0, 1), (0, 1, 0, 0)])
    image = view(PNG)
    doc = {
        "asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0, 1]}],
        "nodes": [{"children": [2]}, {"mesh": 0, "skin": 0}, {"translation": [0, 1, 0]}],
        "meshes": [{"primitives": [{"attributes": attrs, "indices": indices, "material": 0,
                                    "targets": [{"POSITION": delta}]}], "weights": [0]}],
        "materials": [{"pbrMetallicRoughness": {"baseColorTexture": {"index": 0}}}],
        "textures": [{"source": 0, "sampler": 0}], "images": [{"bufferView": image, "mimeType": "image/png"}],
        "samplers": [{"magFilter": 9729, "wrapS": 10497}],
        "skins": [{"joints": [0, 2], "inverseBindMatrices": ibm, "skeleton": 0}],
        "animations": [{"channels": [{"sampler": 0, "target": {"node": 2, "path": "rotation"}}],
                        "samplers": [{"input": times, "output": quats}]}],
        "cameras": [{"type": "perspective", "perspective": {"yfov": 1, "znear": 0.1, "zfar": 10}}],
        "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(blob)}],
    }
    return doc, bytes(blob)


def poke(doc, blob, accessor, offset, code, value):
    """Overwrite one component of an accessor's data."""
    a = doc["accessors"][accessor]
    at = doc["bufferViews"][a["bufferView"]]["byteOffset"] + offset
    out = bytearray(blob)
    struct.pack_into("<" + code, out, at, value)
    return bytes(out)


def run(doc, blob, folder):
    path = os.path.join(folder, "m.glb")
    glbtool.write_glb(path, doc, blob)
    return glbtool.check_full(glbtool.Model(path))


def prim(d): return d["meshes"][0]["primitives"][0]
def attr(d, name): return prim(d)["attributes"][name]
def put(obj, key, value): obj[key] = value


# (what the message must contain, change to the JSON)
BROKEN = [
    ("asset.version", lambda d: put(d["asset"], "version", "2.0.1")),
    ("minVersion", lambda d: put(d["asset"], "minVersion", "2.1")),
    ("cameras: must not be empty", lambda d: put(d, "cameras", [])),
    ("extensionsUsed: entries must be unique", lambda d: put(d, "extensionsUsed", ["KHR_a", "KHR_a"])),
    ("not listed in extensionsUsed", lambda d: put(d["materials"][0], "extensions", {"KHR_materials_unlit": {}})),
    ("scene: index 5", lambda d: put(d, "scene", 5)),
    ("root node", lambda d: put(d["scenes"][0], "nodes", [0, 1, 2])),
    ("rotation must be a unit quaternion", lambda d: put(d["nodes"][2], "rotation", [0, 0, 0, 2])),
    ("cannot be split into translation", lambda d: put(d["nodes"][1], "matrix", [1, 0, 0, 0, 1, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1])),
    ("weights: expected 1", lambda d: put(d["nodes"][1], "weights", [0, 0])),
    ("skin needs a mesh", lambda d: d["nodes"][1].pop("mesh")),
    ("byteStride must be", lambda d: put(d["bufferViews"][0], "byteStride", 6)),
    ("holds more than one kind of data", lambda d: put(d["accessors"][prim(d)["indices"]], "bufferView", 0)),
    ("target is only for vertex and index data", lambda d: put(d["bufferViews"][d["accessors"][d["skins"][0]["inverseBindMatrices"]]["bufferView"]], "target", 34962)),
    ("normalized", lambda d: put(d["accessors"][attr(d, "POSITION")], "normalized", True)),
    ("multiple of 4", lambda d: put(d["accessors"][attr(d, "NORMAL")], "byteOffset", 2)),
    ("min does not match", lambda d: put(d["accessors"][attr(d, "POSITION")], "min", [-1, 0, 0])),
    ("POSITION needs min and max", lambda d: d["accessors"][attr(d, "POSITION")].pop("max")),
    ("TEXCOORD_01", lambda d: put(prim(d)["attributes"], "TEXCOORD_01", attr(d, "TEXCOORD_0"))),
    ("WEIRD", lambda d: put(prim(d)["attributes"], "WEIRD", attr(d, "TEXCOORD_0"))),
    ("no TEXCOORD_1 before", lambda d: put(prim(d)["attributes"], "TEXCOORD_2", attr(d, "TEXCOORD_0"))),
    ("NORMAL: type", lambda d: put(prim(d)["attributes"], "NORMAL", attr(d, "TEXCOORD_0"))),
    ("come in pairs", lambda d: prim(d)["attributes"].pop("WEIGHTS_0")),
    ("divisible by 3", lambda d: put(d["accessors"][prim(d)["indices"]], "count", 2)),
    ("needs TEXCOORD_1", lambda d: put(d["materials"][0], "normalTexture", {"index": 0, "texCoord": 1})),
    ("baseColorFactor", lambda d: put(d["materials"][0]["pbrMetallicRoughness"], "baseColorFactor", [1, 1, 1])),
    ("roughnessFactor", lambda d: put(d["materials"][0]["pbrMetallicRoughness"], "roughnessFactor", 2)),
    ("alphaMode", lambda d: put(d["materials"][0], "alphaMode", "CUTOUT")),
    ("wrapS", lambda d: put(d["samplers"][0], "wrapS", 1)),
    ("exactly one of uri and bufferView", lambda d: put(d["images"][0], "uri", "a.png")),
    ("does not match its data", lambda d: put(d["images"][0], "mimeType", "image/jpeg")),
    ("zfar must be greater", lambda d: put(d["cameras"][0]["perspective"], "zfar", 0.05)),
    ("same target", lambda d: d["animations"][0]["channels"].append(dict(d["animations"][0]["channels"][0]))),
    ("has a matrix", lambda d: (d["nodes"][2].pop("translation"), put(d["nodes"][2], "matrix", list(map(float, [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]))))),
    ("output type", lambda d: put(d["animations"][0]["channels"][0]["target"], "path", "scale")),
    ("needs at least 2 keys", lambda d: (put(d["animations"][0]["samplers"][0], "interpolation", "CUBICSPLINE"), put(d["accessors"][d["animations"][0]["samplers"][0]["input"]], "count", 1))),
    ("morph targets", lambda d: put(d["animations"][0]["channels"][0]["target"], "path", "weights")),
    ("joints: entries must be unique", lambda d: put(d["skins"][0], "joints", [0, 0])),
    ("common root", lambda d: put(d["nodes"][0], "children", [])),
]
# (message, attribute or accessor finder, byte offset, format, new value)
BAD_DATA = [
    ("index 3 is out of range", lambda d: prim(d)["indices"], 0, "H", 3),
    ("highest value of its type", lambda d: prim(d)["indices"], 0, "H", 65535),
    ("NaN or Inf", lambda d: attr(d, "NORMAL"), 0, "f", float("nan")),
    ("TANGENT w must be", lambda d: attr(d, "TANGENT"), 12, "f", 0.5),
    ("COLOR_0 must stay in 0..1", lambda d: attr(d, "COLOR_0"), 0, "f", 1.5),
    ("negative weight", lambda d: attr(d, "WEIGHTS_0"), 8, "f", -0.5),
    ("same joint twice", lambda d: attr(d, "JOINTS_0"), 1, "B", 0),
    ("joint 7", lambda d: attr(d, "JOINTS_0"), 0, "B", 7),
    ("strictly increase", lambda d: d["animations"][0]["samplers"][0]["input"], 4, "f", 0.0),
    ("unit quaternion", lambda d: d["animations"][0]["samplers"][0]["output"], 12, "f", 3.0),
    ("fourth row", lambda d: d["skins"][0]["inverseBindMatrices"], 12, "f", 1.0),
]


def main():
    failures = []
    with tempfile.TemporaryDirectory() as folder:
        doc, blob = valid()
        errors, warnings = run(doc, blob, folder)
        if errors or warnings:
            failures.append("valid asset reported: %s %s" % (errors, warnings))
        for want, change in BROKEN:
            bad = copy.deepcopy(doc)
            change(bad)
            found = run(bad, blob, folder)[0]
            if not any(want in e for e in found):
                failures.append("%r not reported, got %s" % (want, found))
        for want, pick, offset, code, value in BAD_DATA:
            found = run(doc, poke(doc, blob, pick(doc), offset, code, value), folder)[0]
            if not any(want in e for e in found):
                failures.append("%r not reported, got %s" % (want, found))
        # hostile shapes are reported, never a crash
        for junk in ({"asset": {"version": "2.0"}, "nodes": [{"children": "x"}]}, {"asset": 3, "meshes": {}},
                     {"asset": {"version": "2.0"}, "accessors": [{"count": 10**12, "componentType": 5126, "type": "MAT4"}]}):
            try:
                assert run(junk, b"", folder)[0]
            except Exception as e:  # noqa: BLE001
                failures.append("crashed on %s: %r" % (junk, e))
        # a repeated JSON name is a SHOULD rule, so only a warning
        open(os.path.join(folder, "d.gltf"), "w").write('{"asset":{"version":"2.0","version":"2.0"}}')
        report = glbtool.check_full(glbtool.Model(os.path.join(folder, "d.gltf")))
        if report[0] or not any("twice" in w for w in report[1]):
            failures.append("duplicate name not warned: %s" % (report,))
        # GLB container rules
        good = open(os.path.join(folder, "m.glb"), "rb").read()
        for want, chunk in (("one BIN", struct.pack("<II", 4, glbtool.BIN_CHUNK) * 1 + b"\0" * 4),
                            ("one JSON", struct.pack("<II", 4, glbtool.JSON_CHUNK) + b"{}  ")):
            d, b = valid()
            glbtool.write_glb(os.path.join(folder, "m.glb"), d, b)
            data = bytearray(open(os.path.join(folder, "m.glb"), "rb").read()) + chunk
            struct.pack_into("<I", data, 8, len(data))
            try:
                glbtool.parse_glb(bytes(data))
                failures.append("second chunk accepted: " + want)
            except ValueError as e:
                if want not in str(e):
                    failures.append("wrong message for %s: %s" % (want, e))
        # URI clean-up the spec recommends, still confined to the model folder
        open(os.path.join(folder, "a b.bin"), "wb").write(b"1234")
        try:
            assert glbtool.read_uri(" a b.bin\n", folder) == b"1234"
        except Exception as e:  # noqa: BLE001
            failures.append("uri clean-up: %r" % e)
        try:
            glbtool.read_uri("..\\..\\etc\\passwd", folder)
            failures.append("backslash path escaped the folder")
        except (ValueError, OSError):
            pass
    print("\n".join(failures) or "all %d rule checks passed" % (len(BROKEN) + len(BAD_DATA)))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
