"""Needs Blender: run with `blender -b --python selftest.py`, or a Python that has the bpy and numpy modules."""
import json, os, struct, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import bpy, numpy
except ImportError:
    print("make_character: skipped (no bpy)"); sys.exit(0)
import make_character as mc
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'gltf-format', 'scripts'))
import glbtool

with tempfile.TemporaryDirectory() as tmp:
    out = os.path.join(tmp, "hero.glb")
    report = mc.build({"height": 1.6}, out, triangles=8000, texture=256, voxel=0.008, samples=4)
    assert glbtool.check_full(glbtool.Model(out)) == ([], [])      # glTF 2.0 rules, no warnings either
    data = open(out, "rb").read()
    doc = json.loads(data[20:20 + struct.unpack("<I", data[12:16])[0]])
    bones = {doc["nodes"][j]["name"] for s in doc["skins"] for j in s["joints"]}
    need = {"hips", "spine", "chest", "neck", "head", "eye.L", "eye.R"} | {
        f"{n}.{s}" for s in "LR" for n in ("upper_arm", "forearm", "hand", "thigh", "shin", "foot", "toe",
                                           "thumb1", "index1", "index2", "middle1", "ring1", "pinky1")}
    assert need <= bones, sorted(need - bones)
    assert {a["name"] for a in doc["animations"]} == {"idle", "range_of_motion"}, doc["animations"]
    assert len(doc["images"]) >= 3
    body = next(m for m in doc["materials"] if m["name"] == "body")
    assert "normalTexture" in body and "occlusionTexture" in body and "metallicRoughnessTexture" in body["pbrMetallicRoughness"], body
    prims = [p for m in doc["meshes"] for p in m["primitives"]]
    assert all({"JOINTS_0", "WEIGHTS_0", "TEXCOORD_0"} <= set(p["attributes"]) and "JOINTS_1" not in p["attributes"] for p in prims)
    assert report["unweighted_vertices"] == 0 and report["max_influences"] <= 4, report
    assert 6800 <= report["triangles"] <= 9500 and report["high_triangles"] > 5 * report["triangles"], report
    assert abs(report["height"] - 1.6) < 0.03, report
    assert report["stretched_edges"] < 0.02, report     # elbows and knees bent 110 degrees
    assert report["normal_map_detail"] > 2, report      # a flat bake would be 0
print("make_character: all checks passed")

import runpy
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "selftest_props.py"), run_name="__main__")
