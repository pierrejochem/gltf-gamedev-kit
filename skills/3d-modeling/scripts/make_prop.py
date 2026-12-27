#!/usr/bin/env python3
"""Builds a realistic game prop as GLB: detailed model -> baked maps -> light mesh.

    python3 make_prop.py crate crate.glb --material wood=assets/weathered_planks
    blender -b --python make_prop.py -- barrel barrel.glb

Materials are pbr-materials presets, or the path prefix of a texture set (scanned or from a photo).
"""
import argparse, json, math, os, random, sys, tempfile
import bpy, bmesh
from mathutils import Matrix, Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_character as mc

DEFAULTS = {"crate": {"wood": "wood"}, "barrel": {"wood": "wood", "hoop": "rust"}, "rock": {"stone": "stone"}}

def smooth(ob):
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob

def board(name, size, matrix, bevel, segments, material):
    """A bevelled plank whose local Z is its length, so wood grain follows it."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, verts=bm.verts, vec=size)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=segments, affect="EDGES", profile=0.6)
    ob = mc.new_object(name, bm); ob.matrix_world = matrix
    ob["part"] = material
    return smooth(ob)

def crate(high, rng):
    """1 m cube: planks on every face inside a frame."""
    segments, bevel = (4, 0.008) if high else (1, 0.008)
    made = []
    faces = [((0, -1, 0), 0), ((0, 1, 0), 180), ((1, 0, 0), 90), ((-1, 0, 0), -90), ((0, 0, 1), None), ((0, 0, -1), False)]
    for index, (normal, yaw) in enumerate(faces):
        if yaw is None: turn = Matrix.Rotation(math.radians(-90), 4, "X")
        elif yaw is False: turn = Matrix.Rotation(math.radians(90), 4, "X")
        else: turn = Matrix.Rotation(math.radians(yaw), 4, "Z")
        face = Matrix.Translation((0, 0, 0.5)) @ turn          # local: -Y out, X across, Z up the face
        # front and back carry the full frame, sides and lids fit between them: no two faces coincide
        width, height = (1.0 if index < 2 else 0.9), (0.9 if index > 3 else 1.0)
        step = (width - 0.16) / 5
        for i in range(5):
            jitter = rng.uniform(-0.004, 0.004)
            made.append(board(f"plank{index}_{i}", (step - 0.008, 0.03, height - 0.16), face @ Matrix.Translation(((i - 2) * step, -0.458 + jitter, 0)), bevel, segments, "wood"))
        for k, side in enumerate((-1, 1)):
            made.append(board(f"rail{index}_{k}", (0.1, 0.05, width), face @ Matrix.Translation((0, -0.475, side * (height / 2 - 0.05))) @ Matrix.Rotation(math.radians(90), 4, "Y"), bevel, segments, "wood"))
            made.append(board(f"post{index}_{k}", (0.1, 0.05, height - 0.2), face @ Matrix.Translation((side * (width / 2 - 0.05), -0.475, 0)), bevel, segments, "wood"))
    return made

def lathe(name, profile, start, sweep, steps, thickness, material, bevel=0.0, segments=1):
    """A curved strip: profile [(radius, z)] swept around the Z axis, then given thickness."""
    bm = bmesh.new()
    rows = [[bm.verts.new((r * math.cos(start + sweep * i / steps), r * math.sin(start + sweep * i / steps), z))
             for i in range(steps + 1)] for r, z in profile]
    for a, b in zip(rows, rows[1:]):
        for i in range(steps):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = mc.new_object(name, bm)
    mc.apply(ob, "SOLIDIFY", thickness=thickness, offset=-1.0)
    if bevel:
        mc.apply(ob, "BEVEL", width=bevel, segments=segments, limit_method="ANGLE")
    ob["part"] = material
    return smooth(ob)

def barrel(high, rng):
    """0.95 m: separate staves, two lids, four iron hoops."""
    radius = lambda z: 0.27 + 0.07 * math.sin(math.pi * z / 0.95)
    heights = [0.95 * i / (14 if high else 6) for i in range((14 if high else 6) + 1)]
    staves, gap = 18, 0.012 if high else 0.008
    made = [lathe(f"stave{s}", [(radius(z), z) for z in heights], 2 * math.pi * s / staves + gap / 2, 2 * math.pi / staves - gap,
                  3 if high else 1, 0.03, "wood", 0.004 if high else 0.0, 3) for s in range(staves)]
    for name, z in (("bottom", 0.05), ("top", 0.89)):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=64 if high else 24, radius1=radius(z) - 0.02, radius2=radius(z) - 0.02, depth=0.025)
        bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, z))
        lid = mc.new_object(name, bm); lid["part"] = "wood"; made.append(lid)
    for k, z in enumerate((0.04, 0.24, 0.66, 0.86)):
        made.append(lathe(f"hoop{k}", [(radius(h) + 0.008, h) for h in (z, z + 0.025, z + 0.05)], 0, 2 * math.pi,
                          96 if high else 32, 0.009, "hoop", 0.002 if high else 0.0, 2))
    return made

def rock(high, rng):
    """A 0.6 m boulder: layered noise on a sphere, flat underneath."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=7, radius=1)
    offset = Vector((rng.uniform(0, 100), rng.uniform(0, 100), rng.uniform(0, 100)))
    for v in bm.verts:
        d = v.co.normalized()
        bump = 0.35 * noise.fractal(d * 1.3 + offset, 1.0, 2.0, 5) + 0.12 * noise.voronoi(d * 2.5 + offset)[0][0] + 0.02 * noise.fractal(d * 14 + offset, 1.0, 2.0, 3)
        v.co = d * (1 + bump)
        v.co.z = max(v.co.z, -0.55)
    low_z, high_z = min(v.co.z for v in bm.verts), max(v.co.z for v in bm.verts)
    scale = 0.6 / (high_z - low_z)
    for v in bm.verts:
        v.co = Vector((v.co.x * scale, v.co.y * scale, (v.co.z - low_z) * scale))
    ob = mc.new_object("rock", bm); ob["part"] = "stone"
    if not high:
        mc.apply(ob, "DECIMATE", ratio=0.03)
    return [smooth(ob)]

BUILDERS = {"crate": crate, "barrel": barrel, "rock": rock}

def build(kind, out, materials=None, texture=2048, seed=0, samples=16):
    if kind not in BUILDERS:
        raise ValueError(f"unknown prop {kind}, choose from {sorted(BUILDERS)}")
    unknown = set(materials or {}) - set(DEFAULTS[kind])
    if unknown:
        raise ValueError(f"{kind} has no part {sorted(unknown)}; parts: {sorted(DEFAULTS[kind])}")
    materials = {**DEFAULTS[kind], **(materials or {})}
    for value in materials.values():
        mc.check_material(value)
    mc.new_scene()
    with tempfile.TemporaryDirectory() as tmp:
        sources = {part: mc.source_material(value, tmp, min(texture, 1024), seed, dirt=0.55) for part, value in materials.items()}
        high = BUILDERS[kind](True, random.Random(seed))
        for ob in high:
            ob.data.materials.append(sources[ob["part"]])
        low_parts = BUILDERS[kind](False, random.Random(seed))
        mc.only(*low_parts)
        if len(low_parts) > 1:
            bpy.ops.object.join()
        low = bpy.context.view_layer.objects.active
        low.name = low.data.name = kind
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        low.data.materials.clear()
        low.data.validate()
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.004)
        bpy.ops.object.mode_set(mode="OBJECT")
        detail = mc.bake(high, low, texture, samples, cage=0.015, reach=0.05)
        depsgraph = bpy.context.evaluated_depsgraph_get()
        high_triangles = sum(len(p.vertices) - 2 for o in high for p in o.evaluated_get(depsgraph).data.polygons)
        for ob in high:
            bpy.data.objects.remove(ob)
    mc.only(low)
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(out), export_format="GLB", use_selection=True, export_tangents=True, export_extras=False)
    heights = [(low.matrix_world @ v.co).z for v in low.data.vertices]
    return {"file": out, "triangles": sum(len(p.vertices) - 2 for p in low.data.polygons), "high_triangles": high_triangles,
            "texture": texture, "height": max(heights) - min(heights), "lowest": min(heights), "normal_map_detail": round(detail, 1)}

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("kind", choices=sorted(BUILDERS)); p.add_argument("out")
    p.add_argument("--material", action="append", default=[], help="part=preset or part=texture/prefix")
    p.add_argument("--texture", type=int, default=2048); p.add_argument("--seed", type=int, default=0)
    a = p.parse_args(argv)
    print(json.dumps(build(a.kind, a.out, dict(m.split("=", 1) for m in a.material), a.texture, a.seed), indent=2))
