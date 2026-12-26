"""Needs Blender: run with `blender -b --python selftest.py`, or a Python that has the bpy module."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import bpy
except ImportError:
    print("blender_asset: skipped (no bpy)"); sys.exit(0)
import blender_asset as ba

with tempfile.TemporaryDirectory() as tmp:
    ba.reset()
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=1)
    ball = bpy.context.object; ball.name = "Rock"; ball.scale = (2, 2, 2)
    bpy.ops.export_scene.gltf(filepath=os.path.join(tmp, "in.glb"), export_format="GLB")
    before = ba.process(os.path.join(tmp, "in.glb"), report_only=True)
    assert before["objects"][0]["triangles"] == 5120 and "unapplied transform" in before["objects"][0]["issues"], before
    out = os.path.join(tmp, "out.glb")
    ba.process(os.path.join(tmp, "in.glb"), out=out, lods=[0.5, 0.25], collision="godot")
    ba.reset(); bpy.ops.import_scene.gltf(filepath=out)
    names = {o.name: o for o in bpy.context.scene.objects if o.type == "MESH"}
    assert {"Rock", "Rock_LOD1", "Rock_LOD2", "Rock-colonly"} <= set(names), sorted(names)
    tris = lambda n: ba.triangles(names[n])
    assert tris("Rock") == 5120 and 2400 <= tris("Rock_LOD1") <= 2700 and 1200 <= tris("Rock_LOD2") <= 1400, [tris(n) for n in names]
    assert tris("Rock-colonly") <= 255
    assert abs(max(names["Rock"].dimensions) - 4.0) < 0.05 and abs(names["Rock"].scale.x - 1) < 1e-5
    ba.process(os.path.join(tmp, "in.glb"), out=out, collision="unreal")
    ba.reset(); bpy.ops.import_scene.gltf(filepath=out)
    assert "UCX_Rock_00" in {o.name for o in bpy.context.scene.objects}
with tempfile.TemporaryDirectory() as tmp:
    ba.reset()
    bpy.ops.mesh.primitive_uv_sphere_add()
    face = bpy.context.object; face.name = "Face"
    face.shape_key_add(name="Basis"); key = face.shape_key_add(name="Smile"); key.data[0].co.z += 0.5
    bpy.ops.export_scene.gltf(filepath=os.path.join(tmp, "m.glb"), export_format="GLB")
    report = ba.process(os.path.join(tmp, "m.glb"), out=os.path.join(tmp, "o.glb"), lods=[0.5])
    assert any("shape keys" in n for n in report.get("notes", [])), report
    ba.reset(); bpy.ops.import_scene.gltf(filepath=os.path.join(tmp, "o.glb"))
    assert [o.name for o in ba.meshes()] == ["Face"] and ba.meshes()[0].data.shape_keys
print("blender_asset: all checks passed")
