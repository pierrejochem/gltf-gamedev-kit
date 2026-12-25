#!/usr/bin/env python3
"""glbtool: inspect, check, dump, pack and unpack glTF 2.0 / GLB files (stdlib only).

  glbtool.py info   model.glb            summary + budget numbers (JSON)
  glbtool.py check  model.glb            structural checks (not a full validator)
  glbtool.py compat model.glb ENGINE     godot | three | babylon | playcanvas
  glbtool.py dump   model.glb ACCESSOR   decoded accessor values
  glbtool.py pack   model.gltf out.glb   merge buffers and images into one GLB
  glbtool.py unpack model.glb  outdir    write model.gltf + model.bin
"""
import base64
import json
import os
import struct
import sys
import urllib.parse

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import meshopt_decode

MAGIC, JSON_CHUNK, BIN_CHUNK = 0x46546C67, 0x4E4F534A, 0x004E4942
COMP = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4, "MAT3": 9, "MAT4": 16}
MESHOPT = ("KHR_meshopt_compression", "EXT_meshopt_compression")


def parse_glb(data):
    if len(data) < 20:
        raise ValueError("file too short for GLB")
    magic, version, length = struct.unpack_from("<III", data, 0)
    if magic != MAGIC:
        raise ValueError("bad magic")
    if version != 2:
        raise ValueError("GLB container version %d (this tool reads v2)" % version)
    if length != len(data):
        raise ValueError("header length %d != file size %d" % (length, len(data)))
    off, chunks = 12, []
    while off < length:
        if off + 8 > length:
            raise ValueError("truncated chunk header")
        size, kind = struct.unpack_from("<II", data, off)
        if size % 4 or off + 8 + size > length:
            raise ValueError("bad chunk length at offset %d" % off)
        chunks.append((kind, data[off + 8:off + 8 + size]))
        off += 8 + size
    if not chunks or chunks[0][0] != JSON_CHUNK:
        raise ValueError("first chunk must be JSON")
    binary = chunks[1][1] if len(chunks) > 1 and chunks[1][0] == BIN_CHUNK else None
    return json.loads(chunks[0][1].decode("utf-8")), binary


def read_uri(uri, base):
    """Data URI or a relative file inside `base`. Anything else is refused."""
    if uri.startswith("data:"):
        head, payload = uri.split(",", 1)
        return base64.b64decode(payload) if head.endswith(";base64") else urllib.parse.unquote_to_bytes(payload)
    if "://" in uri:
        raise ValueError("remote URI refused: " + uri)
    root = os.path.realpath(base)
    path = os.path.realpath(os.path.join(root, urllib.parse.unquote(uri)))
    if os.path.commonpath([root, path]) != root:
        raise ValueError("URI escapes the model folder: " + uri)
    with open(path, "rb") as f:
        return f.read()


class Model:
    def __init__(self, path):
        with open(path, "rb") as f:
            data = f.read()
        self.base = os.path.dirname(os.path.abspath(path))
        self.glb = data[:4] == b"glTF"
        self.json, self.bin = parse_glb(data) if self.glb else (json.loads(data.decode("utf-8")), None)
        self._buffers, self._views = {}, {}

    def buffer(self, i):
        if i not in self._buffers:
            b = self.json["buffers"][i]
            if "uri" in b:
                blob = read_uri(b["uri"], self.base)
            elif i == 0 and self.bin is not None:
                blob = self.bin
            else:
                raise ValueError("buffer %d has no data" % i)
            if len(blob) < b["byteLength"]:
                raise ValueError("buffer %d shorter than byteLength" % i)
            self._buffers[i] = blob[:b["byteLength"]]
        return self._buffers[i]

    def view(self, i):
        if i not in self._views:
            v = self.json["bufferViews"][i]
            ext = next((v.get("extensions", {})[n] for n in MESHOPT if n in v.get("extensions", {})), None)
            if ext:
                start = ext.get("byteOffset", 0)
                src = self.buffer(ext["buffer"])[start:start + ext["byteLength"]]
                out = meshopt_decode.decode(src, ext["count"], ext["byteStride"], ext["mode"], ext.get("filter", "NONE"))
            else:
                start = v.get("byteOffset", 0)
                out = self.buffer(v["buffer"])[start:start + v["byteLength"]]
                if len(out) != v["byteLength"]:
                    raise ValueError("bufferView %d out of range" % i)
            self._views[i] = out
        return self._views[i]

    def _elements(self, view, offset, count, ctype, kind, stride=None):
        code, size = COMP[ctype]
        n = NCOMP[kind]
        rows = {"MAT2": 2, "MAT3": 3, "MAT4": 4}.get(kind, n)
        cols = n // rows
        col = rows * size
        if cols > 1:
            col = (col + 3) & ~3                       # matrix columns are 4-byte aligned
        elem = col * cols
        stride = stride or elem
        data = self.view(view)
        if count and offset + (count - 1) * stride + elem > len(data):
            raise ValueError("accessor reads past bufferView %d" % view)
        fmt = "<%d%s" % (rows, code)
        out = []
        for i in range(count):
            v = []
            for c in range(cols):
                v += struct.unpack_from(fmt, data, offset + i * stride + c * col)
            out.append(v)
        return out

    def accessor(self, i, normalize=True):
        a = self.json["accessors"][i]
        ctype, kind, count = a["componentType"], a["type"], a["count"]
        if "bufferView" in a:
            stride = self.json["bufferViews"][a["bufferView"]].get("byteStride")
            values = self._elements(a["bufferView"], a.get("byteOffset", 0), count, ctype, kind, stride)
        else:
            values = [[0] * NCOMP[kind] for _ in range(count)]
        sp = a.get("sparse")
        if sp:
            ix, vx = sp["indices"], sp["values"]
            idx = self._elements(ix["bufferView"], ix.get("byteOffset", 0), sp["count"], ix["componentType"], "SCALAR")
            rep = self._elements(vx["bufferView"], vx.get("byteOffset", 0), sp["count"], ctype, kind)
            for (j,), v in zip(idx, rep):
                values[j] = v
        if normalize and a.get("normalized"):
            div = {5120: 127.0, 5121: 255.0, 5122: 32767.0, 5123: 65535.0}[ctype]
            values = [[max(c / div, -1.0) for c in v] for v in values]
        return values


def triangle_count(mode, n):
    return n // 3 if mode == 4 else max(n - 2, 0) if mode in (5, 6) else 0


def image_size(blob):
    if blob[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", blob[16:24])
    if blob[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(blob):
            marker, size = blob[i + 1], struct.unpack(">H", blob[i + 2:i + 4])[0]
            if marker in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", blob[i + 5:i + 9])
                return (w, h)
            i += 2 + size
    if blob[:12] == b"\xabKTX 20\xbb\r\n\x1a\n":
        return struct.unpack("<II", blob[20:28])
    return None


def info(m):
    j = m.json
    acc = j.get("accessors", [])
    meshes = j.get("meshes", [])
    stats = []
    for mesh in meshes:
        tris = verts = 0
        for p in mesh["primitives"]:
            pos = p.get("attributes", {}).get("POSITION")
            if pos is None:
                continue
            verts += acc[pos]["count"]
            n = acc[p["indices"]]["count"] if "indices" in p else acc[pos]["count"]
            tris += triangle_count(p.get("mode", 4), n)
        stats.append((tris, verts, len(mesh["primitives"])))
    instances = [n["mesh"] for n in j.get("nodes", []) if "mesh" in n]
    images = []
    for img in j.get("images", []):
        try:
            blob = read_uri(img["uri"], m.base) if "uri" in img else m.view(img["bufferView"])
            images.append({"mime": img.get("mimeType"), "bytes": len(blob), "size": image_size(blob)})
        except (OSError, ValueError, KeyError) as e:
            images.append({"error": str(e)})
    return {
        "version": j.get("asset", {}).get("version"),
        "generator": j.get("asset", {}).get("generator"),
        "extensionsUsed": j.get("extensionsUsed", []),
        "extensionsRequired": j.get("extensionsRequired", []),
        "counts": {k: len(j.get(k, [])) for k in ("scenes", "nodes", "meshes", "materials", "textures", "images", "animations", "skins", "cameras", "accessors")},
        "drawCallsPerScene": sum(stats[i][2] for i in instances),
        "trianglesDrawn": sum(stats[i][0] for i in instances),
        "uniqueTriangles": sum(s[0] for s in stats),
        "uniqueVertices": sum(s[1] for s in stats),
        "maxJoints": max((len(s["joints"]) for s in j.get("skins", [])), default=0),
        "animations": [a.get("name", str(i)) for i, a in enumerate(j.get("animations", []))],
        "images": images,
    }


def check(m):
    """Returns a list of problems. Use the Khronos glTF-Validator for conformance."""
    j, errors = m.json, []
    if not str(j.get("asset", {}).get("version", "")).startswith("2."):
        errors.append("asset.version must be 2.x")
    for name in j.get("extensionsRequired", []):
        if name not in j.get("extensionsUsed", []):
            errors.append("%s required but not in extensionsUsed" % name)
    parents = {}
    for i, n in enumerate(j.get("nodes", [])):
        if "matrix" in n and any(k in n for k in ("translation", "rotation", "scale")):
            errors.append("node %d has both matrix and TRS" % i)
        for c in n.get("children", []):
            if c in parents:
                errors.append("node %d has two parents" % c)
            parents[c] = i
    for start in parents:
        seen, k = set(), start
        while k in parents and k not in seen:
            seen.add(k)
            k = parents[k]
        if k in seen:
            errors.append("node cycle at %d" % start)
            break
    draco = "KHR_draco_mesh_compression" in j.get("extensionsUsed", [])
    for i, a in enumerate(j.get("accessors", [])):
        if draco and "bufferView" not in a:
            continue
        try:
            values = m.accessor(i, normalize=False)
        except (ValueError, KeyError, IndexError, struct.error) as e:
            errors.append("accessor %d: %s" % (i, e))
            continue
        if a["componentType"] == 5126 and any(c != c or abs(c) == float("inf") for v in values for c in v):
            errors.append("accessor %d contains NaN or Inf" % i)
    for mi, mesh in enumerate(j.get("meshes", [])):
        for pi, p in enumerate(mesh["primitives"]):
            where = "mesh %d primitive %d" % (mi, pi)
            attrs = p.get("attributes", {})
            counts = {j["accessors"][a]["count"] for a in attrs.values()}
            if len(counts) > 1:
                errors.append(where + ": attribute counts differ")
            pos = attrs.get("POSITION")
            if pos is not None and not {"min", "max"} <= set(j["accessors"][pos]):
                errors.append(where + ": POSITION needs min/max")
            if "indices" in p and counts and not (draco and "bufferView" not in j["accessors"][p["indices"]]):
                try:
                    if max(v[0] for v in m.accessor(p["indices"])) >= min(counts):
                        errors.append(where + ": index out of range")
                except (ValueError, KeyError, struct.error):
                    pass
    return errors


def pack(m, out):
    j = json.loads(json.dumps(m.json))
    blob, offsets = bytearray(), []
    for i in range(len(j.get("buffers", []))):
        b = j["buffers"][i]
        fallback = "uri" not in b and not (i == 0 and m.bin is not None)
        if fallback:
            raise ValueError("cannot pack placeholder/fallback buffers; use gltf-transform copy")
        while len(blob) % 4:
            blob.append(0)
        offsets.append(len(blob))
        blob += m.buffer(i)
    for v in j.get("bufferViews", []):
        for target in [v] + [v.get("extensions", {}).get(n) for n in MESHOPT]:
            if target:
                target["byteOffset"] = target.get("byteOffset", 0) + offsets[target["buffer"]]
                target["buffer"] = 0
    for img in j.get("images", []):
        if "uri" in img:
            data = read_uri(img["uri"], m.base)
            img["mimeType"] = img.get("mimeType") or ("image/png" if data[:4] == b"\x89PNG" else "image/jpeg" if data[:2] == b"\xff\xd8" else "image/ktx2" if data[1:4] == b"KTX" else "image/webp")
            while len(blob) % 4:
                blob.append(0)
            j.setdefault("bufferViews", []).append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)})
            img["bufferView"] = len(j["bufferViews"]) - 1
            del img["uri"]
            blob += data
    if blob:
        j["buffers"] = [{"byteLength": len(blob)}]
    write_glb(out, j, bytes(blob))


def write_glb(path, doc, binary):
    text = json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    text += b" " * (-len(text) % 4)
    body = struct.pack("<II", len(text), JSON_CHUNK) + text
    if binary:
        binary += b"\0" * (-len(binary) % 4)
        body += struct.pack("<II", len(binary), BIN_CHUNK) + binary
    with open(path, "wb") as f:
        f.write(struct.pack("<III", MAGIC, 2, 12 + len(body)) + body)


def unpack(m, outdir):
    if m.bin is None:
        raise ValueError("no BIN chunk to unpack")
    os.makedirs(outdir, exist_ok=True)
    j = json.loads(json.dumps(m.json))
    j["buffers"][0]["uri"] = "model.bin"
    with open(os.path.join(outdir, "model.bin"), "wb") as f:
        f.write(m.buffer(0))
    with open(os.path.join(outdir, "model.gltf"), "w", encoding="utf-8") as f:
        json.dump(j, f, indent=2)


def _ext(prefix, names):
    return {prefix + n for n in names.split()}


# Extensions each loader handles, read from its source in Dec 2026 (see engine skills).
_WEB_MAT = "clearcoat dispersion emissive_strength ior iridescence sheen specular transmission unlit volume anisotropy"
SUPPORT = {
    "godot": _ext("KHR_", "animation_pointer lights_punctual materials_emissive_strength materials_pbrSpecularGlossiness materials_unlit node_visibility texture_transform texture_basisu collision_shapes physics_rigid_bodies")
    | _ext("", "GODOT_single_root GODOT_rest_transform EXT_texture_webp OMI_collider OMI_physics_body OMI_physics_shape"),
    "three": _ext("KHR_materials_", _WEB_MAT + " diffuse_roughness")
    | _ext("KHR_", "draco_mesh_compression lights_punctual mesh_quantization meshopt_compression texture_basisu texture_transform")
    | _ext("EXT_", "materials_bump meshopt_compression mesh_gpu_instancing texture_avif texture_webp"),
    "babylon": _ext("KHR_materials_", _WEB_MAT + " diffuse_roughness diffuse_transmission variants volume_scatter pbrSpecularGlossiness coat fuzz scatter")
    | _ext("KHR_", "animation_pointer draco_mesh_compression gaussian_splatting interactivity lights_punctual mesh_quantization node_hoverability node_selectability node_visibility texture_basisu texture_transform xmp_json_ld")
    | _ext("EXT_", "lights_area lights_ies lights_image_based mesh_gpu_instancing meshopt_compression texture_avif texture_webp")
    | {"MSFT_lod"},
    "playcanvas": _ext("KHR_materials_", _WEB_MAT + " diffuse_transmission variants pbrSpecularGlossiness")
    | _ext("KHR_", "draco_mesh_compression gaussian_splatting lights_punctual meshopt_compression texture_basisu texture_transform")
    | _ext("EXT_", "mesh_gpu_instancing meshopt_compression texture_webp"),
}
# PlayCanvas: the parser never names this extension but passes `normalized` to the vertex format.
SUPPORT["playcanvas"].add("KHR_mesh_quantization")


def compat(m, engine):
    have = SUPPORT[engine]
    required = m.json.get("extensionsRequired", [])
    return {
        "blocking": [e for e in required if e not in have],
        "ignored": [e for e in m.json.get("extensionsUsed", []) if e not in have and e not in required],
    }


def main(argv):
    need = {"compat": 3, "dump": 3, "pack": 3, "unpack": 3}
    if len(argv) < 2 or "--help" in argv or "-h" in argv or len(argv) < need.get(argv[0], 2):
        print(__doc__)
        return 2
    cmd, model = argv[0], Model(argv[1])
    if cmd == "info":
        print(json.dumps(info(model), indent=2))
    elif cmd == "check":
        errors = check(model)
        print("\n".join(errors) or "OK")
        return 1 if errors else 0
    elif cmd == "compat":
        report = compat(model, argv[2])
        print(json.dumps(report, indent=2))
        return 1 if report["blocking"] else 0
    elif cmd == "dump":
        print(json.dumps(model.accessor(int(argv[2]))))
    elif cmd == "pack":
        pack(model, argv[2])
    elif cmd == "unpack":
        unpack(model, argv[2])
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (ValueError, OSError, KeyError, IndexError) as e:
        sys.exit("error: %s" % e)
