import json, math, os, struct, tempfile, motion as m

def near(a, b, e=1e-6): assert abs(a - b) < e, (a, b)

assert m.gait_weights(0, 1.5, 4.5) == (1, 0, 0) and m.gait_weights(9, 1.5, 4.5) == (0, 0, 1)
near(m.gait_weights(3, 1.5, 4.5)[2], 0.5)
near(m.cycle_rate(3, (0, 0.5, 0.5), 1.4, 3.2), 3 / 2.3)

names = ["mixamorig:Hips", "mixamorig:LeftShoulder", "mixamorig:LeftArm", "mixamorig:LeftForeArm", "mixamorig:LeftUpLeg",
         "mixamorig:LeftLeg", "mixamorig:LeftFoot"]
got = m.map_bones(names)
assert got["upperArmL"] == "mixamorig:LeftArm" and got["shinL"] == "mixamorig:LeftLeg" and got["hips"] == names[0]
assert m.map_bones(["thigh_r", "calf_r", "foot_r"])["shinR"] == "calf_r"
assert m.map_bones(["J_Bip_L_UpperLeg"])["thighL"] == "J_Bip_L_UpperLeg"

# a two-footed gait at 1.4 m/s written to a real GLB: feet slide back while down, swing forward while up
def foot(p):
    p %= 1.0
    if p < 0.5:
        return [0.0, -0.9, 0.35 - 1.4 * p]
    return [0.0, -0.9 + 0.2 * math.sin((p - 0.5) * 2 * math.pi), -0.35 + 1.4 * (p - 0.5)]

def write_walk(path, travel):
    N = 41
    times = [i / (N - 1) for i in range(N)]
    nodes = [{"name": "Hips", "translation": [0, 1, 0], "children": [1, 3]},
             {"name": "LeftUpLeg", "translation": [0.1, 0, 0], "children": [2]}, {"name": "LeftFoot"},
             {"name": "RightUpLeg", "translation": [-0.1, 0, 0], "children": [4]}, {"name": "RightFoot"}]
    tracks = [(2, [foot(t) for t in times]), (4, [foot(t + 0.5) for t in times]),
              (0, [[0, 1, travel * t] for t in times])]
    blob, views, accessors = b"", [], []
    def add(rows, kind):
        nonlocal blob
        flat = [c for r in rows for c in r]
        data = struct.pack("<%df" % len(flat), *flat)
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)}); blob += data
        acc = {"bufferView": len(views) - 1, "componentType": 5126, "count": len(rows), "type": kind}
        if kind == "SCALAR": acc["min"], acc["max"] = [min(flat)], [max(flat)]
        accessors.append(acc); return len(accessors) - 1
    time_acc = add([[t] for t in times], "SCALAR")
    samplers = [{"input": time_acc, "output": add(v, "VEC3")} for _, v in tracks]
    channels = [{"sampler": i, "target": {"node": n, "path": "translation"}} for i, (n, _) in enumerate(tracks)]
    doc = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": nodes, "buffers": [{"byteLength": len(blob)}],
           "bufferViews": views, "accessors": accessors, "animations": [{"name": "walk", "samplers": samplers, "channels": channels}]}
    text = json.dumps(doc).encode(); text += b" " * (-len(text) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(text) + len(blob)) + struct.pack("<II", len(text), 0x4E4F534A) + text
                + struct.pack("<II", len(blob), 0x004E4942) + blob)

with tempfile.TemporaryDirectory() as tmp:
    for travel in (0.0, 1.4):  # in place, and with root motion
        path = os.path.join(tmp, "walk.glb"); write_walk(path, travel)
        report = m.analyse(path)
        clip = report["clips"][0]
        near(clip["speed"], 1.4, 0.05); near(clip["stride"], 1.4, 0.05); near(clip["plant"], 0.0, 0.051)
        near(clip["root_motion"], travel, 1e-4)
        assert report["missing_bones"] and "footL" not in report["missing_bones"]
print("motion: all checks passed")
