"""Headless Blender: inspect or prepare a game asset.
usage: blender -b --python blender_asset.py -- in.(glb|gltf|fbx|obj|blend) [--out out.glb]
         [--lods 0.5,0.25] [--collision godot|unreal]
Without --out it only reports. With --out it applies transforms, merges doubled vertices,
recalculates normals, adds LODs and a convex collision hull, and writes a GLB. The input is not changed.
"""
import argparse, json, os, sys
import bmesh, bpy

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def load(path):
    reset()
    ext = os.path.splitext(path)[1].lower()
    if ext == ".blend":
        bpy.ops.wm.open_mainfile(filepath=path)
    elif ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=path)
    else:
        raise ValueError("unsupported file type " + ext)

def meshes():
    # the glTF importer adds helper meshes for bone shapes; they are not part of the asset
    shapes = {b.custom_shape for o in bpy.context.scene.objects if o.type == "ARMATURE" for b in o.pose.bones if b.custom_shape}
    return [o for o in bpy.context.scene.objects if o.type == "MESH" and o not in shapes]

def triangles(obj):
    obj.data.calc_loop_triangles()
    return len(obj.data.loop_triangles)

def inspect(obj):
    issues = []
    if any(abs(s - 1) > 1e-4 for s in obj.scale) or any(abs(r) > 1e-4 for r in obj.rotation_euler):
        issues.append("unapplied transform")
    if obj.data.uv_layers.active is None:
        issues.append("no UVs")
    bm = bmesh.new(); bm.from_mesh(obj.data)
    if any(not e.is_manifold for e in bm.edges):
        issues.append("open or non-manifold edges")
    if any(f.calc_area() < 1e-10 for f in bm.faces):
        issues.append("zero-area faces")
    bm.free()
    if len(obj.material_slots) > 3:
        issues.append("more than 3 materials")
    return {"name": obj.name, "triangles": triangles(obj), "materials": len(obj.material_slots), "issues": issues}

def select(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True); bpy.context.view_layer.objects.active = obj

def clean(obj):
    if not obj.find_armature() and obj.data.users == 1:  # applying transforms would break skinning and instances
        select(obj)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bm = bmesh.new(); bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)  # UVs and normals live on loops, so seams survive
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data); bm.free()

def copy_of(obj, name):
    new = obj.copy(); new.data = obj.data.copy(); new.name = name
    bpy.context.scene.collection.objects.link(new)
    return new

def add_lods(obj, ratios):
    for level, ratio in enumerate(ratios, 1):
        lod = copy_of(obj, "%s_LOD%d" % (obj.name, level))
        select(lod)
        mod = lod.modifiers.new("decimate", "DECIMATE"); mod.ratio = ratio
        # before any armature modifier, so only the decimation is baked
        bpy.ops.object.modifier_move_to_index(modifier=mod.name, index=0)
        bpy.ops.object.modifier_apply(modifier=mod.name)

def add_hull(obj, engine, max_triangles=255):
    name = obj.name + "-colonly" if engine == "godot" else "UCX_%s_00" % obj.name
    hull = copy_of(obj, name); hull.data.materials.clear()
    bm = bmesh.new(); bm.from_mesh(hull.data)
    result = bmesh.ops.convex_hull(bm, input=bm.verts)
    inside = {e for e in result["geom_interior"] + result["geom_unused"] if isinstance(e, bmesh.types.BMVert) and e.is_valid}
    bmesh.ops.delete(bm, geom=list(inside), context="VERTS")
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(hull.data); bm.free()
    if triangles(hull) > max_triangles:
        select(hull)
        mod = hull.modifiers.new("decimate", "DECIMATE"); mod.ratio = max_triangles * 0.95 / triangles(hull)
        bpy.ops.object.modifier_apply(modifier=mod.name)

def process(path, out=None, lods=(), collision=None, report_only=False):
    load(path)
    report = {"file": path, "objects": [inspect(o) for o in meshes()]}
    if report_only or not out:
        return report
    for obj in list(meshes()):
        clean(obj)
        if lods and obj.data.shape_keys:
            report.setdefault("notes", []).append("%s: no LODs, it has shape keys (make them by hand)" % obj.name)
        elif lods:
            add_lods(obj, lods)
        if collision and not obj.find_armature():
            add_hull(obj, collision)
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB")
    report["written"] = out
    return report

def main(argv):
    ap = argparse.ArgumentParser(prog="blender_asset.py")
    ap.add_argument("input"); ap.add_argument("--out"); ap.add_argument("--lods", default=""); ap.add_argument("--collision", choices=["godot", "unreal"])
    a = ap.parse_args(argv)
    if a.out and os.path.abspath(a.out) == os.path.abspath(a.input):
        sys.exit("--out must differ from the input")
    lods = [float(x) for x in a.lods.split(",") if x]
    print(json.dumps(process(os.path.abspath(a.input), a.out and os.path.abspath(a.out), lods, a.collision), indent=1))

if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
