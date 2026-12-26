#!/usr/bin/env python3
"""Locomotion helpers and a clip analyser. Stdlib only.
usage: python3 motion.py model.glb     what speed each clip was animated for, stride, foot plant, root motion
"""
import json, math, os, re, sys

_skills = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path += [os.path.join(_skills, "gltf-format", "scripts"), os.path.join(_skills, "gltf-runtime", "scripts")]
import glbtool, gltf_math  # noqa: E402

def gait_weights(speed, walk, run):
    """(idle, walk, run) blend weights for a ground speed."""
    if speed <= walk:
        t = max(0.0, min(1.0, speed / walk))
        return (1 - t, t, 0)
    t = max(0.0, min(1.0, (speed - walk) / max(run - walk, 0.01)))
    return (0, 1 - t, t)

def cycle_rate(speed, weights, walk_stride, run_stride):
    """Gait cycles per second that keep the planted foot still."""
    _, walk, run = weights
    moving = walk + run
    if speed <= 0 or moving <= 0:
        return 0.0
    stride = (walk * walk_stride + run * run_stride) / moving
    return speed / (stride * max(0.35, min(1.0, moving)))

def map_bones(names):
    """Humanoid bones by name (Mixamo, Blender/Unreal, VRM, plain). Same rules as the preview's motion.js."""
    tidy = []
    for name in names:
        s = re.sub(r"^.*:", "", name)
        s = re.sub(r"^(mixamorig\d*|J_Bip_|J_Adj_|DEF[-_.]?|Bip0?1[ _]?)", "", s, flags=re.I)
        side = ""
        hit = re.match(r"(left|right)[ _.-]?", s, re.I) or re.match(r"([LR])[ _.-]", s)
        if hit:
            side, s = hit.group(1)[0].upper(), s[hit.end():]
        else:
            hit = re.search(r"[ _.-](left|right|l|r)$", s, re.I) or re.search(r"(Left|Right|L|R)$", s)
            if hit:
                side, s = hit.group(1)[0].upper(), s[:hit.start()]
            elif re.match(r"C[ _]", s):
                s = s[2:]
        tidy.append((name, side, re.sub(r"[^a-z0-9]", "", s.lower())))
    out = {}
    def pick(key, side, *patterns):
        for pattern in patterns:
            for name, bone_side, part in tidy:
                if bone_side == side and re.search(pattern, part):
                    out[key] = name
                    return
    pick("hips", "", r"^(hips?|pelvis)$")
    pick("spine", "", r"^spine0*1?$", r"^(spine|torso|abdomen)")
    pick("chest", "", r"^(upperchest|chest)$", r"^spine0*[23]$")
    pick("head", "", r"^head$")
    for s in "LR":
        pick("thigh" + s, s, r"^(upleg|upperleg|thigh)$")
        pick("shin" + s, s, r"^(leg|lowerleg|shin|calf)$")
        pick("foot" + s, s, r"^foot$")
        pick("upperArm" + s, s, r"^(upperarm|arm)$")
        pick("foreArm" + s, s, r"^(forearm|lowerarm)$")
    return out

def stride_info(left, right, duration):
    """left/right: one sampled cycle as (height, forward) per foot. Returns speed, stride, plant phase."""
    n, speeds, contact = len(left), [], None
    for foot in (left, right):
        low, high = min(y for y, _ in foot), max(y for y, _ in foot)
        down = [y <= low + max((high - low) * 0.2, 0.005) for y, _ in foot]
        for i in range(n):
            j = (i + 1) % n
            if down[i] and down[j] and foot[j][1] < foot[i][1]:
                speeds.append((foot[i][1] - foot[j][1]) / (duration / n))
        contact = contact or down
    if len(speeds) < 3:
        return None
    speed = sorted(speeds)[len(speeds) // 2]
    if speed < 0.05:
        return None
    start = max((i for i in range(n) if contact[i]), key=lambda i: left[i][1])
    return {"speed": speed, "stride": speed * duration, "plant": start / n}

def _posed(model, animation, t):
    """World matrices of all nodes at time t."""
    nodes = [dict(n) for n in model.json.get("nodes", [])]
    for channel in animation["channels"]:
        target, path = channel["target"].get("node"), channel["target"]["path"]
        if target is None or path == "weights":
            continue
        sampler = animation["samplers"][channel["sampler"]]
        times = [v[0] for v in model.accessor(sampler["input"])]
        value = gltf_math.sample(times, model.accessor(sampler["output"]), t, sampler.get("interpolation", "LINEAR"), path == "rotation")
        nodes[target].pop("matrix", None)
        nodes[target][path] = value
    return gltf_math.world_matrices(nodes)

def analyse(path, samples=48):
    model = glbtool.Model(path)
    nodes = model.json.get("nodes", [])
    names = [n.get("name", "") for n in nodes]
    bones = map_bones([n for n in names if n])
    index = {key: names.index(name) for key, name in bones.items()}
    wanted = ("hips", "thighL", "shinL", "footL", "thighR", "shinR", "footR", "upperArmL", "foreArmL", "upperArmR", "foreArmR")
    report = {"bones": bones, "missing_bones": [k for k in wanted if k not in bones], "clips": []}
    for number, animation in enumerate(model.json.get("animations", [])):
        times = [v[0] for s in animation["samplers"] for v in model.accessor(s["input"])]
        begin, duration = min(times), max(times) - min(times)
        clip = {"name": animation.get("name", "clip %d" % number), "duration": duration}
        report["clips"].append(clip)
        if duration <= 0 or not {"hips", "footL", "footR"} <= set(index):
            continue
        feet, hips_path, forward = ([], []), [], None
        for k in range(samples + 1):
            world = _posed(model, animation, begin + duration * k / samples)
            place = {key: [world[i][12], world[i][13], world[i][14]] for key, i in index.items()}
            hips_path.append(place["hips"])
            if forward is None:  # the character's front from its hips: left minus right is its left side
                a, b = ("thighL", "thighR") if {"thighL", "thighR"} <= set(index) else ("footL", "footR")
                x, z = place[a][0] - place[b][0], place[a][2] - place[b][2]
                length = math.hypot(x, z)
                forward = (-z / length, x / length) if length > 1e-6 else (0.0, 1.0)
            if k < samples:
                for side, key in enumerate(("footL", "footR")):
                    rel = [p - h for p, h in zip(place[key], place["hips"])]
                    feet[side].append((place[key][1], rel[0] * forward[0] + rel[2] * forward[1]))
        clip["root_motion"] = math.hypot(hips_path[-1][0] - hips_path[0][0], hips_path[-1][2] - hips_path[0][2])
        clip.update(stride_info(feet[0], feet[1], duration) or {})
    return report

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    print(json.dumps(analyse(sys.argv[1]), indent=1))
