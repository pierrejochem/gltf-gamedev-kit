"""Needs Blender (bpy) and numpy."""
import io, json, os, struct, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import bpy, numpy as np
except ImportError:
    print("make_prop: skipped (no bpy)"); sys.exit(0)
import make_character as mc, make_prop as mp, render_model as rm
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'gltf-format', 'scripts'))
import glbtool

def glb(path):
    data = open(path, "rb").read(); n = struct.unpack("<I", data[12:16])[0]
    return json.loads(data[20:20 + n]), data[28 + n:]

def channel_mean(path, image_name, channel):
    doc, blob = glb(path)
    view = doc["bufferViews"][next(i for i in doc["images"] if i["name"] == image_name)["bufferView"]]
    start = view.get("byteOffset", 0)
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        f.write(blob[start:start + view["byteLength"]])
    img = bpy.data.images.load(f.name); px = np.array(img.pixels[:]).reshape(-1, img.channels); os.unlink(f.name)
    return float(px[:, channel].mean())

with tempfile.TemporaryDirectory() as tmp:
    for kind, size in (("crate", 1.0), ("barrel", 0.95), ("rock", 0.6)):
        out = os.path.join(tmp, kind + ".glb")
        report = mp.build(kind, out, texture=256, samples=4)
        doc, _ = glb(out)
        assert glbtool.check_full(glbtool.Model(out)) == ([], []), glbtool.check_full(glbtool.Model(out))
        assert len(doc["meshes"]) == 1 and len(doc["materials"]) == 1, kind
        assert 100 <= report["triangles"] <= 6000 and report["high_triangles"] > 3 * report["triangles"], report
        assert abs(report["height"] - size) < 0.12 * size and abs(report["lowest"]) < 0.01, report
        assert report["normal_map_detail"] > 2, report
        metal = channel_mean(out, "orm", 2)
        assert (metal > 0.04) if kind == "barrel" else (metal < 0.01), (kind, metal)
    # a texture set on disk (a scan, or a photo conversion) works wherever a preset name does
    mc.mm.write("leather", tmp, 64)
    report = mp.build("crate", os.path.join(tmp, "c2.glb"), materials={"wood": os.path.join(tmp, "leather")}, texture=128, samples=2)
    assert report["normal_map_detail"] > 2
    for bad in ({"wood": "nothing"}, {"lid": "wood"}):
        try: mp.build("crate", os.path.join(tmp, "c3.glb"), materials=bad, texture=64); raise AssertionError("accepted " + str(bad))
        except ValueError: pass
    shots = rm.render(os.path.join(tmp, "crate.glb"), os.path.join(tmp, "view"), size=96, samples=4)
    assert len(shots) == 3 and all(os.path.getsize(s) > 1000 for s in shots), shots
print("make_prop and render_model: all checks passed")
