#!/usr/bin/env python3
"""Path-traced check renders of a GLB, lit by an HDRI or a built-in studio.

    python3 render_model.py hero.glb shots/hero --hdri scans/studio.hdr
"""
import argparse, math, os, sys
import bpy
from mathutils import Vector

def render(glb, out, hdri=None, size=1024, samples=96, views=(("front", 25), ("side", 110), ("back", 205))):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(glb))
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    corners = [o.matrix_world @ Vector(c) for o in scene.objects if o.type == "MESH" for c in o.bound_box]
    low = Vector(map(min, zip(*corners))); top = Vector(map(max, zip(*corners)))
    centre, radius = (low + top) / 2, (top - low).length / 2
    world = scene.world = bpy.data.worlds.new("w"); world.use_nodes = True
    background = world.node_tree.nodes["Background"]
    if hdri:
        sky = world.node_tree.nodes.new("ShaderNodeTexEnvironment"); sky.image = bpy.data.images.load(os.path.abspath(hdri))
        world.node_tree.links.new(sky.outputs["Color"], background.inputs["Color"])
    else:
        background.inputs["Color"].default_value = (0.21, 0.23, 0.26, 1)
        for pitch, yaw, energy, colour in ((50, -35, 3.2, (1, .95, .88)), (65, 70, 1.0, (.85, .9, 1)), (55, 160, 2.2, (1, 1, 1))):
            light = bpy.data.lights.new("sun", "SUN"); light.energy, light.color, light.angle = energy, colour, math.radians(12)
            ob = bpy.data.objects.new("sun", light); scene.collection.objects.link(ob)
            ob.rotation_euler = (math.radians(pitch), 0, math.radians(yaw))
    bpy.ops.mesh.primitive_plane_add(size=radius * 40, location=(centre.x, centre.y, low.z))
    bpy.context.object.is_shadow_catcher = True
    camera = bpy.data.cameras.new("c"); camera.lens = 85
    eye = bpy.data.objects.new("c", camera); scene.collection.objects.link(eye); scene.camera = eye
    scene.render.engine = "CYCLES"; scene.cycles.samples = samples
    scene.render.resolution_x = scene.render.resolution_y = size
    distance = radius / math.sin(camera.angle / 2) * 1.05
    files = []
    for name, azimuth in views:
        a = math.radians(azimuth)
        away = Vector((math.sin(a), -math.cos(a), 0.35)).normalized() * distance
        eye.location = centre + away; eye.rotation_euler = (-away).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = f"{os.path.abspath(out)}_{name}.png"
        bpy.ops.render.render(write_still=True); files.append(scene.render.filepath)
    return files

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("glb"); p.add_argument("out"); p.add_argument("--hdri"); p.add_argument("--size", type=int, default=1024)
    p.add_argument("--samples", type=int, default=96)
    a = p.parse_args(argv)
    print("\n".join(render(a.glb, a.out, a.hdri, a.size, a.samples)))
