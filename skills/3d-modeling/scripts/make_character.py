#!/usr/bin/env python3
"""Builds a rigged, textured humanoid GLB: detailed high-poly -> baked maps -> game mesh.

    python3 make_character.py hero.glb --spec hero.json          (needs: pip install bpy numpy)
    blender -b --python make_character.py -- hero.glb

spec keys (all optional): height (m), build (girth, 1 = average), head (size), seed,
materials {skin, torso, legs, boots, gloves: a preset of the pbr-materials skill}.
"""
import argparse, json, math, os, sys, tempfile
import bpy, bmesh
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "pbr-materials", "scripts"))
import make_material as mm

DEFAULTS = {"height": 1.8, "build": 1.0, "head": 1.0, "seed": 0,
            "materials": {"skin": "skin", "torso": "fabric", "legs": "fabric", "boots": "leather", "gloves": "skin"}}
FINGERS = {"thumb": (-0.030, 0.55, 0.0125), "index": (-0.024, 1.0, 0.0095), "middle": (-0.002, 1.08, 0.0097),
           "ring": (0.020, 1.0, 0.0092), "pinky": (0.041, 0.82, 0.0082)}   # across the palm, length, radius

def skeleton(spec):
    """{bone: (head, tail, parent)} in metres for a 1.8 m figure in A-pose, facing -Y, left = +X."""
    b = {"hips": ((0, 0, .98), (0, 0, 1.08), None), "spine": ((0, 0, 1.08), (0, .005, 1.24), "hips"),
         "chest": ((0, .005, 1.24), (0, .01, 1.48), "spine"), "neck": ((0, .01, 1.50), (0, 0, 1.58), "chest"),
         "head": ((0, 0, 1.58), (0, 0, 1.80), "neck")}
    for s, x in (("L", 1), ("R", -1)):
        shoulder, elbow, wrist = Vector((x * .19, .01, 1.45)), Vector((x * .37, .02, 1.23)), Vector((x * .52, -.01, 1.02))
        d = (wrist - elbow).normalized(); palm = wrist + d * .085
        b[f"clavicle.{s}"] = ((x * .03, .01, 1.45), tuple(shoulder), "chest")
        b[f"upper_arm.{s}"] = (tuple(shoulder), tuple(elbow), f"clavicle.{s}")
        b[f"forearm.{s}"] = (tuple(elbow), tuple(wrist), f"upper_arm.{s}")
        b[f"hand.{s}"] = (tuple(wrist), tuple(palm), f"forearm.{s}")
        for name, (across, length, _) in FINGERS.items():
            side = Vector((0, 1, 0)) * across * 1.25
            start = wrist + d * .03 + side if name == "thumb" else palm + side
            way = (d + Vector((0, -.8, 0))).normalized() if name == "thumb" else (d + side * .8).normalized()
            mid = start + way * .042 * length; end = mid + way * .034 * length
            b[f"{name}1.{s}"] = (tuple(start), tuple(mid), f"hand.{s}")
            b[f"{name}2.{s}"] = (tuple(mid), tuple(end), f"{name}1.{s}")
        b[f"thigh.{s}"] = ((x * .10, 0, .96), (x * .11, -.01, .53), "hips")
        b[f"shin.{s}"] = ((x * .11, -.01, .53), (x * .115, .02, .09), f"thigh.{s}")
        b[f"foot.{s}"] = ((x * .115, .02, .09), (x * .115, -.10, .035), f"shin.{s}")
        b[f"toe.{s}"] = ((x * .115, -.10, .035), (x * .115, -.17, .03), f"foot.{s}")
        b[f"eye.{s}"] = ((x * .031, -.074, 1.695), (x * .031, -.11, 1.695), "head")
    return b

def volumes(spec):
    """Tapered capsules and ellipsoids that make up the body: (region, start, end, r_start, r_end, squash_y)."""
    g, h = spec["build"], spec["head"]
    v = [("legs", (0, 0, .92), (0, 0, 1.06), .145 * g, .128 * g, .72), ("torso", (0, 0, 1.04), (0, .005, 1.24), .125 * g, .14 * g, .66),
         ("torso", (0, .005, 1.22), (0, .012, 1.40), .14 * g, .18 * g, .62), ("torso", (-.12, .012, 1.42), (.12, .012, 1.42), .085 * g, .085 * g, .9),
         ("skin", (0, .012, 1.47), (0, 0, 1.62), .058 * g, .052, 1.0),
         ("skin", (0, .004, 1.685), (0, 0, 1.715), .093 * h, .095 * h, 1.08),       # skull
         ("skin", (0, -.022, 1.63), (0, -.012, 1.68), .055 * h, .075 * h, 1.0),     # jaw
         ("skin", (0, -.088 * h, 1.69), (0, -.103 * h, 1.658), .008, .013, 1.0),    # nose
         ("skin", (-.02, -.080 * h, 1.628), (.02, -.080 * h, 1.628), .0062, .0062, 1.0),   # lips
         ("skin", (-.052, -.07 * h, 1.722), (.052, -.07 * h, 1.722), .017, .017, 1.0)]     # brow
    for x in (1, -1):
        v += [("skin", (x * .092 * h, .006, 1.665), (x * .099 * h, .016, 1.71), .012, .02, .7),   # ear
              ("torso", (x * .09, .01, 1.45), (x * .20, .01, 1.44), .08 * g, .066 * g, .9),
              ("torso", (x * .19, .01, 1.45), (x * .37, .02, 1.23), .062 * g, .040 * g, 1.0),
              ("torso", (x * .37, .02, 1.23), (x * .40, .014, 1.19), .040 * g, .042 * g, 1.0),
              ("skin", (x * .40, .014, 1.19), (x * .52, -.01, 1.02), .042 * g, .025, 1.0),
              ("legs", (x * .082, .004, .93), (x * .11, -.01, .53), .080 * g, .054 * g, 1.0),
              ("legs", (x * .065, .035, .94), (x * .07, .035, .93), .078 * g, .078 * g, .8),      # buttock
              ("torso", (x * .025, -.035, 1.34), (x * .10, -.035, 1.36), .058 * g, .062 * g, .7),  # chest
              ("torso", (x * .03, .022, 1.52), (x * .14, .015, 1.465), .040 * g, .050 * g, .8),    # trapezius
              ("legs", (x * .11, -.01, .53), (x * .112, .005, .33), .054 * g, .058 * g, 1.0),
              ("boots", (x * .112, .005, .34), (x * .115, .02, .09), .063 * g, .048 * g, 1.0),
              ("boots", (x * .115, .04, .048), (x * .115, -.09, .042), .048, .050, 1.0),
              ("boots", (x * .115, -.09, .040), (x * .115, -.155, .033), .050, .033, 1.0)]
    bones = skeleton(spec)
    for s in "LR":
        wrist, palm = Vector(bones[f"hand.{s}"][0]), Vector(bones[f"hand.{s}"][1])
        for across in (-.02, 0, .022):
            v.append(("gloves", tuple(wrist), tuple(palm + Vector((0, across, 0))), .022, .016, 1.0))
        for name, (_, _, r) in FINGERS.items():
            a, b = bones[f"{name}1.{s}"], bones[f"{name}2.{s}"]
            v += [("gloves", a[0], a[1], r * 1.15, r, 1.0), ("gloves", b[0], b[1], r, r * .85, 1.0)]
    return v

def capsule(into, start, end, r0, r1, squash):
    """A convex hull of two spheres, appended to `into`; squash flattens it front to back."""
    a, b = Vector(start), Vector(end); points = []
    unit = bmesh.new(); bmesh.ops.create_icosphere(unit, subdivisions=3, radius=1)
    for centre, r in ((a, r0), (b, r1)):
        points += [(v.co.x * r + centre.x, v.co.y * r * squash + centre.y, v.co.z * r + centre.z) for v in unit.verts]
    unit.free()
    bm = bmesh.new()
    hull = bmesh.ops.convex_hull(bm, input=[bm.verts.new(p) for p in points])
    bmesh.ops.delete(bm, geom=list({v for v in hull["geom_interior"] if isinstance(v, bmesh.types.BMVert)}), context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("part"); bm.to_mesh(me); bm.free(); into.from_mesh(me); bpy.data.meshes.remove(me)

def new_object(name, bm):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob

def only(*objects):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[-1]

def apply(ob, kind, **settings):
    only(ob); mod = ob.modifiers.new(kind, kind)
    for key, value in settings.items():
        setattr(mod, key, value)
    bpy.ops.object.modifier_apply(modifier=mod.name)

def seg_distance(p, a, b):
    """Distance from points p (N,3) to segment ab."""
    ab = b - a; t = np.clip((p - a) @ ab / max(ab @ ab, 1e-12), 0, 1)
    return np.linalg.norm(p - a - t[:, None] * ab, axis=1)

def high_poly(spec, voxel):
    bm = bmesh.new()
    parts = volumes(spec)
    for _, a, b, r0, r1, squash in parts:
        capsule(bm, a, b, r0, r1, squash)
    ob = new_object("high", bm)
    apply(ob, "REMESH", mode="VOXEL", voxel_size=voxel)
    apply(ob, "SMOOTH", factor=0.6, iterations=4)
    for v in ob.data.vertices:                                       # an almond opening the eyeball shows through
        for x in (-.031, .031):
            d = ((v.co.x - x) / .016) ** 2 + ((v.co.z - 1.695) / .0095) ** 2
            if d < 1 and -.13 < v.co.y < -.05:
                v.co.y = max(v.co.y, -.072 - .012 * d * d)
    return ob, parts

def image(path, colour):
    img = bpy.data.images.load(path); img.colorspace_settings.name = "sRGB" if colour else "Non-Color"
    img.pack(); return img

TILES = {"wood": 0.6, "stone": 0.8, "rust": 0.5, "metal": 0.5}   # metres one preset tile covers

def texture_set(value, folder, size, seed):
    """{map: file} and the metres one tile covers, for a preset name or a texture set's path prefix."""
    if value in mm.PRESETS:
        mm.write(value, folder, size, seed)
        value, tile = os.path.join(folder, value), TILES.get(value, 0.2)
    else:
        tile = 1.0
        if os.path.isfile(value + ".json"):
            tile = json.load(open(value + ".json")).get("tile_metres", tile)
    files = {key: f"{value}_{key}.{ext}" for key in ("basecolor", "orm", "normal", "height") for ext in ("png", "jpg")
             if os.path.isfile(f"{value}_{key}.{ext}")}
    return files, tile

def check_material(value):
    if value not in mm.PRESETS and not any(os.path.isfile(f"{value}_basecolor.{e}") for e in ("png", "jpg")):
        raise ValueError(f"unknown material {value}: use a preset {sorted(mm.PRESETS)} or a path prefix with a _basecolor image")

def source_material(value, folder, size, seed, dirt=0.0):
    """Box projected, so the high-poly needs no UVs; its height map becomes relief in the baked normal map.
    Metalness is carried by emission, which can be baked; a metallic surface would bake as black."""
    files, tile = texture_set(value, folder, size, seed)
    mat = bpy.data.materials.new(os.path.basename(value)); mat.use_nodes = True
    tree = mat.node_tree; bsdf = tree.nodes["Principled BSDF"]
    coords = tree.nodes.new("ShaderNodeTexCoord"); scale = tree.nodes.new("ShaderNodeMapping")
    scale.inputs["Scale"].default_value = (1 / tile,) * 3
    shift = tree.nodes.new("ShaderNodeVectorMath")                           # each part samples its own spot
    info = tree.nodes.new("ShaderNodeObjectInfo"); tree.links.new(info.outputs["Random"], shift.inputs[1])
    tree.links.new(coords.outputs["Object"], shift.inputs[0]); tree.links.new(shift.outputs[0], scale.inputs["Vector"])
    def tex(key, colour):
        node = tree.nodes.new("ShaderNodeTexImage"); node.image = image(files[key], colour)
        node.projection = "BOX"; node.projection_blend = 0.3
        tree.links.new(scale.outputs["Vector"], node.inputs["Vector"]); return node
    colour = tex("basecolor", True).outputs["Color"]
    if dirt:                                                                 # grime gathers in crevices
        occlusion = tree.nodes.new("ShaderNodeAmbientOcclusion"); occlusion.inputs["Distance"].default_value = 0.05
        grime = tree.nodes.new("ShaderNodeMapRange"); grime.inputs["To Min"].default_value = 1 - dirt
        tree.links.new(occlusion.outputs["AO"], grime.inputs["Value"])
        scaled = tree.nodes.new("ShaderNodeVectorMath"); scaled.operation = "SCALE"
        tree.links.new(colour, scaled.inputs[0]); tree.links.new(grime.outputs["Result"], scaled.inputs["Scale"])
        colour = scaled.outputs[0]
    tree.links.new(colour, bsdf.inputs["Base Color"])
    if "orm" in files:
        split = tree.nodes.new("ShaderNodeSeparateColor"); tree.links.new(tex("orm", False).outputs["Color"], split.inputs["Color"])
        tree.links.new(split.outputs["Green"], bsdf.inputs["Roughness"])
        tree.links.new(split.outputs["Blue"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 1.0
    if "height" in files:
        bump = tree.nodes.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = 0.0003 if value == "skin" else 0.0012
        bump.inputs["Strength"].default_value = 0.8
        tree.links.new(tex("height", False).outputs["Color"], bump.inputs["Height"])
        tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def paint_regions(ob, parts, materials):
    """Each face takes the material of the volume whose surface it is closest to."""
    centres = np.array([p.center for p in ob.data.polygons])
    scores = np.stack([seg_distance(centres, np.array(a), np.array(b)) - (r0 + r1) / 2 for _, a, b, r0, r1, _ in parts])
    regions = list(materials)
    for m in materials.values():
        ob.data.materials.append(m)
    pick = np.array([regions.index(p[0]) for p in parts])[scores.argmin(0)]
    # straight hems instead of wherever two volumes happen to meet: collar and boot tops
    region = np.array(regions)[pick]
    x, z = np.abs(centres[:, 0]), centres[:, 2]
    around = np.hypot(centres[:, 0], centres[:, 1] - .01)               # distance from the neck's axis
    collar = (around < .13) & (z > 1.40) & (z < 1.56)     # the chin starts above
    region[collar] = np.where((around[collar] < .074) & (z[collar] > 1.47), "skin", "torso")
    leg = (x < .25) & (z < .50)
    region[leg] = np.where(z[leg] < .34, "boots", "legs")
    ob.data.polygons.foreach_set("material_index", np.array([regions.index(r) for r in region], np.int32))

def low_poly(high, spec, triangles):
    ob = high.copy(); ob.data = high.data.copy(); ob.name = "body"; bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.clear()
    count = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    apply(ob, "DECIMATE", ratio=min(1.0, triangles / count), use_collapse_triangulate=True, use_symmetry=True, symmetry_axis="X")
    ob.data.name = "body"; ob.data.validate()
    only(ob); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.004)
    bpy.ops.object.mode_set(mode="OBJECT")
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob

def bake(highs, low, size, samples, cage=0.006, reach=0.014):
    """Cycles, high -> low: base colour, roughness, normal; occlusion from the low-poly itself."""
    scene = bpy.context.scene; scene.render.engine = "CYCLES"; scene.cycles.device = "CPU"
    mat = bpy.data.materials.new("body"); mat.use_nodes = True; low.data.materials.append(mat)
    target = mat.node_tree.nodes.new("ShaderNodeTexImage"); mat.node_tree.nodes.active = target
    def run(kind, colour, **extra):
        img = bpy.data.images.new(kind.lower(), size, size, alpha=False)
        img.colorspace_settings.name = "sRGB" if colour else "Non-Color"; target.image = img
        away = kind != "AO"
        only(*([*highs, low] if away else [low]))
        for high in highs:
            high.hide_render = not away
        scene.cycles.samples = 1 if away else samples
        bpy.ops.object.bake(type=kind, use_selected_to_active=away, cage_extrusion=cage, max_ray_distance=reach, margin=8, **extra)
        return img
    colour = run("DIFFUSE", True, pass_filter={"COLOR"})
    rough = run("ROUGHNESS", False); metal = run("EMIT", False); normal = run("NORMAL", False); ao = run("AO", False)
    def pixels(img):
        a = np.empty(size * size * 4, np.float32); img.pixels.foreach_get(a); return a.reshape(size, size, 4)
    packed = pixels(ao); packed[..., 1] = pixels(rough)[..., 0]; packed[..., 2] = pixels(metal)[..., 0]
    orm = bpy.data.images.new("orm", size, size, alpha=False); orm.colorspace_settings.name = "Non-Color"
    orm.pixels.foreach_set(packed.ravel())
    for img in (colour, normal, orm):
        img.pack()
    detail = float(pixels(normal)[..., :2].std() * 255)
    finish(mat, target, colour, normal, orm)
    return detail

def finish(mat, spare, colour, normal, orm):
    tree = mat.node_tree; tree.nodes.remove(spare); bsdf = tree.nodes["Principled BSDF"]
    def tex(img):
        node = tree.nodes.new("ShaderNodeTexImage"); node.image = img; return node
    tree.links.new(tex(colour).outputs["Color"], bsdf.inputs["Base Color"])
    nmap = tree.nodes.new("ShaderNodeNormalMap"); tree.links.new(tex(normal).outputs["Color"], nmap.inputs["Color"])
    tree.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    split = tree.nodes.new("ShaderNodeSeparateColor"); tree.links.new(tex(orm).outputs["Color"], split.inputs["Color"])
    tree.links.new(split.outputs["Green"], bsdf.inputs["Roughness"]); tree.links.new(split.outputs["Blue"], bsdf.inputs["Metallic"])
    group = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")   # the exporter reads occlusion from this
    group.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    out = tree.nodes.new("ShaderNodeGroup"); out.node_tree = group
    tree.links.new(split.outputs["Red"], out.inputs["Occlusion"])

def armature(bones):
    arm = bpy.data.armatures.new("rig"); ob = bpy.data.objects.new("rig", arm); bpy.context.scene.collection.objects.link(ob)
    only(ob); bpy.ops.object.mode_set(mode="EDIT")
    for name, (head, tail, _) in bones.items():
        e = arm.edit_bones.new(name); e.head, e.tail = head, tail
    for name, (_, _, parent) in bones.items():
        if parent:
            arm.edit_bones[name].parent = arm.edit_bones[parent]
    bpy.ops.armature.select_all(action="SELECT"); bpy.ops.armature.calculate_roll(type="GLOBAL_POS_Y")
    bpy.ops.object.mode_set(mode="OBJECT")
    for name in bones:
        if name.startswith("eye."):
            arm.bones[name].use_deform = False      # the eyeballs are bound to it by hand
    return ob

def skin(low, rig, bones):
    """Blender's heat weights; vertices it misses follow the nearest bone. Four influences, normalised."""
    only(low, rig); bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    names = [n for n in bones if not n.startswith("eye.")]
    co = np.array([v.co for v in low.data.vertices])
    nearest = np.stack([seg_distance(co, np.array(bones[n][0]), np.array(bones[n][1])) for n in names]).argmin(0)
    groups = {n: low.vertex_groups.get(n) or low.vertex_groups.new(name=n) for n in names}
    missed = 0
    for v in low.data.vertices:
        ws = sorted(((g.weight, g.group) for g in v.groups if g.weight > 1e-4), reverse=True)
        if not ws:
            ws = [(1.0, groups[names[nearest[v.index]]].index)]; missed += 1
        keep = ws[:4]; total = sum(w for w, _ in keep)
        for g in [g.group for g in v.groups]:
            low.vertex_groups[g].remove([v.index])
        for w, g in keep:
            low.vertex_groups[g].add([v.index], w / total, "REPLACE")
    return missed

EYE_TRIANGLES = 2 * 1280

def eyes(rig, bones):
    white, iris = (bpy.data.materials.new(n) for n in ("eye_white", "eye_iris"))
    for mat, colour in ((white, (.75, .72, .68, 1)), (iris, (.04, .02, .01, 1))):
        mat.use_nodes = True; bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = colour; bsdf.inputs["Roughness"].default_value = 0.08
    made = []
    for s in "LR":
        centre = Vector(bones[f"eye.{s}"][0]); bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=4, radius=0.0145)
        for f in bm.faces:
            f.material_index = 1 if f.calc_center_median().y < -0.0132 else 0; f.smooth = True
        uv = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            for loop in f.loops:
                loop[uv].uv = (0.5 + loop.vert.co.x * 30, 0.5 + loop.vert.co.z * 30)
        bmesh.ops.translate(bm, verts=bm.verts, vec=centre)
        ob = new_object(f"eye_{s}", bm); ob.data.materials.append(white); ob.data.materials.append(iris)
        ob.vertex_groups.new(name=f"eye.{s}").add(range(len(ob.data.vertices)), 1.0, "REPLACE")
        ob.parent = rig; ob.modifiers.new("rig", "ARMATURE").object = rig
        rig.data.bones[f"eye.{s}"].use_deform = True
        made.append(ob)
    return made

def turn(rig, name, axis, degrees):
    """Rotate a pose bone about a world axis, whatever its roll."""
    bone = rig.pose.bones[name]; rest = bone.bone.matrix_local.to_quaternion()
    from mathutils import Quaternion
    q = Quaternion(axis, math.radians(degrees))
    bone.rotation_mode = "QUATERNION"; bone.rotation_quaternion = rest.inverted() @ q @ rest

X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)

def animate(rig):
    """A breathing idle, and a range-of-motion clip that bends every joint for checking the skin."""
    def clip(name, frames, pose):
        action = bpy.data.actions.new(name); rig.animation_data_create().action = action
        for frame in range(0, frames + 1, 4):
            posed = pose(frame / frames)
            for bone in rig.pose.bones:
                turn(rig, bone.name, *posed.get(bone.name, (X, 0)))
                bone.keyframe_insert("rotation_quaternion", frame=frame + 1)
        track = rig.animation_data.nla_tracks.new(); track.name = name
        track.strips.new(name, 1, action); rig.animation_data.action = None
    wave = lambda p: math.sin(2 * math.pi * p)
    clip("idle", 96, lambda p: {"spine": (X, 0.8 * wave(p)), "chest": (X, 1.2 * wave(p)), "head": (X, -0.8 * wave(p)),
                                "upper_arm.L": (Y, 1.5 * wave(p)), "upper_arm.R": (Y, -1.5 * wave(p))})
    def stretch(p):
        k = math.sin(math.pi * p); pose = {"chest": (Z, 20 * wave(p)), "head": (Z, -35 * wave(p)), "spine": (X, 10 * k)}
        for s, x in (("L", 1), ("R", -1)):
            pose.update({f"upper_arm.{s}": (Y, -70 * x * k), f"forearm.{s}": (X, -100 * k), f"thigh.{s}": (X, -60 * k * (x > 0)),
                         f"shin.{s}": (X, 100 * k * (x > 0)), f"eye.{s}": (Z, 20 * wave(p))})
            for finger in FINGERS:
                pose[f"{finger}1.{s}"] = pose[f"{finger}2.{s}"] = (Y, 45 * x * k)
        return pose
    clip("range_of_motion", 120, stretch)
    for bone in rig.pose.bones:
        turn(rig, bone.name, X, 0)

def stretched_edges(low, rig):
    """Share of edges that more than double in length with elbows and knees bent hard."""
    def lengths():
        dg = bpy.context.evaluated_depsgraph_get(); ev = low.evaluated_get(dg); me = ev.to_mesh()
        co = np.array([v.co for v in me.vertices]); pairs = np.array([e.vertices for e in me.edges]); ev.to_mesh_clear()
        return np.linalg.norm(co[pairs[:, 0]] - co[pairs[:, 1]], axis=1)
    rest = lengths()
    for s in "LR":
        turn(rig, f"forearm.{s}", X, -110); turn(rig, f"shin.{s}", X, 110)
    bpy.context.view_layer.update(); bent = lengths()
    for s in "LR":
        turn(rig, f"forearm.{s}", X, 0); turn(rig, f"shin.{s}", X, 0)
    bpy.context.view_layer.update()
    return float((bent > 2 * rest + 0.004).mean())

def new_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.world = bpy.data.worlds.new("w")
    bpy.context.scene.world.light_settings.distance = 0.25                   # short range occlusion

def build(spec=None, out="character.glb", triangles=20000, texture=2048, voxel=0.004, samples=16):
    spec = {**DEFAULTS, **(spec or {})}
    spec["materials"] = {**DEFAULTS["materials"], **spec["materials"]} if spec.get("materials") else dict(DEFAULTS["materials"])
    for value in spec["materials"].values():
        check_material(value)
    new_scene()
    with tempfile.TemporaryDirectory() as tmp:
        high, parts = high_poly(spec, voxel)
        cache = {p: source_material(p, tmp, min(texture, 1024), spec["seed"]) for p in set(spec["materials"].values())}
        paint_regions(high, parts, {region: cache[p] for region, p in spec["materials"].items()})
        low = low_poly(high, spec, max(triangles - EYE_TRIANGLES, 1000))  # the budget covers the eyes
        detail = bake([high], low, texture, samples)
        high_triangles = sum(len(p.vertices) - 2 for p in high.data.polygons)
        bpy.data.objects.remove(high)
    bones = skeleton(spec)
    rig = armature(bones)
    missed = skin(low, rig, bones)
    balls = eyes(rig, bones)
    animate(rig)
    stretched = stretched_edges(low, rig)
    scale = spec["height"] / max((low.matrix_world @ v.co).z for v in low.data.vertices)
    rig.scale = (scale,) * 3
    only(low, *balls, rig)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(out), export_format="GLB", use_selection=True,
                              export_animation_mode="NLA_TRACKS", export_image_format="AUTO", export_tangents=True)
    meshes = [low, *balls]
    return {"file": out, "triangles": sum(len(p.vertices) - 2 for o in meshes for p in o.data.polygons),
            "high_triangles": high_triangles, "bones": len(rig.data.bones), "texture": texture,
            "height": max(v.co.z for v in low.data.vertices), "normal_map_detail": round(detail, 1),
            "weighted_by_distance": missed, "stretched_edges": round(stretched, 4),
            "unweighted_vertices": sum(not v.groups for o in meshes for v in o.data.vertices),
            "max_influences": max(len(v.groups) for o in meshes for v in o.data.vertices)}

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("out"); p.add_argument("--spec"); p.add_argument("--triangles", type=int, default=20000)
    p.add_argument("--texture", type=int, default=2048); p.add_argument("--voxel", type=float, default=0.004)
    a = p.parse_args(argv)
    spec = json.load(open(a.spec)) if a.spec else {}
    print(json.dumps(build(spec, a.out, a.triangles, a.texture, a.voxel), indent=2))
