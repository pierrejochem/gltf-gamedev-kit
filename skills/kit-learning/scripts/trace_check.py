#!/usr/bin/env python3
"""Check a game trace (JSON, version 1) for things that behave unlike the real world.
Metres, seconds, degrees, Y up. Usage: trace_check.py TRACE [--json]
Top-level "incomplete": {check: why} says the recording lacks data for that check: it can FAIL, not PASS.
A character frame with "ground": null has an unknown floor.
Exit 0: no findings (some checks may say NOT TESTED). 1: findings, or nothing tested. 2: bad trace."""
import argparse, json, math, sys

TOUCH = 0.02  # largest gap or drift, in metres, that still counts as touching or still
LIMIT = TOUCH + 1e-9  # so that exactly TOUCH passes despite float rounding
ROLES = ("resting", "hanging", "flying", "door", "fire", "fuel")
CHECKED = ("resting", "hanging", "fuel")  # roles that need support and must stay put
ANCHORED = CHECKED + ("door",)  # doors need support too, but they move

class TraceError(ValueError):
    """The trace is unreadable or malformed; the message names the field."""

def _need(ok, field, what):
    if not ok:
        raise TraceError(f"{field}: {what}")

def _num(v, field):
    # the range test also rejects NaN, infinity and huge integers
    _need(type(v) in (int, float) and -1e12 < v < 1e12, field, "expected a finite number")

def _nums(v, n, field):
    _need(isinstance(v, list) and len(v) == n, field, f"expected {n} numbers")
    for x in v:
        _num(x, field)

def _obj(v, field):
    _need(isinstance(v, dict), field, "expected an object")
    return v

def _name(v, field):
    _need(isinstance(v, str) and v != "", field, "expected a non-empty string")

def _items(parent, key, prefix=""):
    """(object, field name) for each entry of an optional list of objects."""
    v = parent.get(key, [])
    _need(isinstance(v, list), prefix + key, "expected a list")
    return [(_obj(x, f"{prefix}{key}[{i}]"), f"{prefix}{key}[{i}]") for i, x in enumerate(v)]

def _by_id(trace, key):
    seen = {}
    for x, at in _items(trace, key):
        _name(x.get("id"), at + ".id")
        _need(x["id"] not in seen, at + ".id", f"duplicate id {x['id']!r}")
        seen[x["id"]] = (x, at)
    return seen

def _validate(trace):
    _obj(trace, "trace")
    _need(type(trace.get("version")) is int and trace["version"] == 1, "version", "expected 1")
    _num(trace.get("ground"), "ground")
    for name, why in _obj(trace.get("incomplete", {}), "incomplete").items():
        _need(name in CHECKS, "incomplete." + name, "not a check")
        _name(why, "incomplete." + name)
    props = _by_id(trace, "props")
    for p, at in props.values():
        _need(p.get("role", "resting") in ROLES, at + ".role", "expected one of " + ", ".join(ROLES))
        _nums(p.get("min"), 3, at + ".min")
        _nums(p.get("max"), 3, at + ".max")
        _need(all(a <= b for a, b in zip(p["min"], p["max"])), at + ".max", "is below min")
        if "mount" in p:
            _need(isinstance(p["mount"], str) and p["mount"] in props, at + ".mount", "unknown prop id")
    role = {i: p.get("role", "resting") for i, (p, _) in props.items()}
    for f, at in _items(trace, "frames"):
        _num(f.get("t"), at + ".t")
        for i, centre in _obj(f.get("props", {}), at + ".props").items():
            _need(i in props, f"{at}.props.{i}", "unknown prop id")
            _nums(centre, 3, f"{at}.props.{i}")
    for i, (d, at) in _by_id(trace, "doors").items():
        _need(role.get(i) == "door", at + ".id", "no prop with this id and role door")
        _nums(d.get("hinge"), 3, at + ".hinge")
        _nums(d.get("limit"), 2, at + ".limit")
        _need(d["limit"][0] <= d["limit"][1], at + ".limit", "expected [low, high]")
        last = None
        for s, sat in _items(d, "samples", at + "."):
            _num(s.get("t"), sat + ".t")
            _num(s.get("deg"), sat + ".deg")
            _need(last is None or s["t"] > last, sat + ".t", "is not after the sample before it")
            last = s["t"]
        for o, oat in _items(d, "overlaps", at + "."):
            _num(o.get("deg"), oat + ".deg")
            _name(o.get("with"), oat + ".with")
    for f, at in _by_id(trace, "flames").values():
        _nums(f.get("origin"), 3, at + ".origin")
        if "light" in f:
            _nums(f["light"], 3, at + ".light")
        fuel = f.get("fuel")
        _need(isinstance(fuel, str) and role.get(fuel) == "fuel", at + ".fuel", "no prop with this id and role fuel")
    for c, at in _by_id(trace, "characters").values():
        feet = c.get("feet")
        _need(isinstance(feet, list) and len(feet) == 2, at + ".feet", "expected 2 joint names")
        for name in feet:
            _name(name, at + ".feet")
        for joint, limit in _obj(c.get("limits", {}), at + ".limits").items():
            _nums(limit, 2, f"{at}.limits.{joint}")
        last = None
        for f, fat in _items(c, "frames", at + "."):
            _num(f.get("t"), fat + ".t")
            _need(last is None or f["t"] > last, fat + ".t", "is not after the frame before it")
            last = f["t"]
            if isinstance(f.get("ground"), list):
                _nums(f["ground"], 2, fat + ".ground")
            elif f.get("ground") is not None:
                _num(f["ground"], fat + ".ground")
            _nums(f.get("root"), 3, fat + ".root")
            joints = _obj(f.get("joints"), fat + ".joints")
            for joint, pos in joints.items():
                _nums(pos, 3, f"{fat}.joints.{joint}")
            for name in feet:
                _need(name in joints, f"{fat}.joints", f"foot joint {name!r} is missing")
            for joint, deg in _obj(f.get("angles", {}), fat + ".angles").items():
                _num(deg, f"{fat}.angles.{joint}")

def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            trace = json.load(f)
    except OSError as e:
        raise TraceError(f"{path}: {e.strerror}")
    except (ValueError, RecursionError) as e:
        raise TraceError(f"{path}: not valid JSON ({e})")
    _validate(trace)
    return trace

def _finding(check, ident, message, value):
    return {"check": check, "id": ident, "message": message,
            "value": None if value is None else round(value, 4)}

def _over(a, b):
    """True when the two boxes share ground area (x and z)."""
    return all(a["min"][i] < b["max"][i] and b["min"][i] < a["max"][i] for i in (0, 2))

def _gap(a, b):
    return math.hypot(*(max(0, a["min"][i] - b["max"][i], b["min"][i] - a["max"][i]) for i in range(3)))

def _holds(b, a):
    """b carries a resting box a: a's underside is at b's top, or a names b as its mount (a book in
    a bookcase) and its underside is within b's height."""
    if not _over(a, b):
        return False
    under = a["min"][1]
    if a.get("mount") == b["id"]:
        return b["min"][1] - LIMIT <= under <= b["max"][1] + LIMIT
    return abs(under - b["max"][1]) <= LIMIT

def _supported(props, ground):
    """Ids held up by a chain that reaches the ground: resting on a top or in a named carrier,
    hanging from a touched mount, or (doors) touching anything already held."""
    waiting = [p for p in props if p.get("role", "resting") in ANCHORED]
    by_id = {p["id"]: p for p in props}
    done = set()
    while True:
        new = []
        for p in waiting:
            role, grounded = p.get("role", "resting"), p["min"][1] - ground <= LIMIT
            if role == "hanging":
                m = p.get("mount")
                ok = m in done and _gap(p, by_id[m]) <= LIMIT
            elif role == "door":
                ok = grounded or any(_gap(p, by_id[i]) <= LIMIT for i in done)
            else:
                ok = grounded or any(_holds(by_id[i], p) for i in done)
            if ok:
                new.append(p)
        if not new:
            return done
        done.update(p["id"] for p in new)
        waiting = [p for p in waiting if p["id"] not in done]

def check_floating(trace):
    props, ground, found = trace.get("props", []), trace["ground"], []
    done = _supported(props, ground)
    by_id = {p["id"]: p for p in props}
    for p in props:
        ident, role = p["id"], p.get("role", "resting")
        if role not in ANCHORED or ident in done:
            continue
        if role == "hanging":
            mount = by_id.get(p.get("mount"))
            gap = None if mount is None else _gap(p, mount)
            why = ("hanging without a mount" if mount is None else
                   "does not touch its mount" if gap > LIMIT else "its mount is not supported")
        else:
            below = [b["max"][1] for b in props if b is not p and _over(p, b)
                     and b["max"][1] <= p["min"][1] + LIMIT and b.get("role") not in ("flying", "fire")]
            gap = max(0, p["min"][1] - max([ground] + below))
            why = ("door reaches neither the ground nor a supported prop" if role == "door" else
                   f"not resting on anything, gap {gap:.3f} m" if gap > LIMIT else
                   "rests only on unsupported props")
        found.append(_finding("floating", ident, why, gap))
    return found

def _samples(trace):
    """id: recorded centres, for every prop that must stay put."""
    return {p["id"]: [f["props"][p["id"]] for f in trace.get("frames", []) if p["id"] in f.get("props", {})]
            for p in trace.get("props", []) if p.get("role", "resting") in CHECKED}

def check_drift(trace):
    found = []
    for ident, seen in _samples(trace).items():
        drift = max((math.dist(seen[0], c) for c in seen), default=0)
        if drift > LIMIT:
            found.append(_finding("drift", ident, f"drifted {drift:.3f} m during the recording", drift))
    return found

def _has_anchored(trace):
    return any(p.get("role", "resting") in ANCHORED for p in trace.get("props", []))

def _has_motion(trace):
    samples = _samples(trace)
    return bool(samples) and all(len(seen) >= 2 for seen in samples.values())

HINGE_REACH = 0.05  # metres a hinge may sit from the door's side edge
MAX_STEP = 15  # degrees a door may turn between two samples
SAME_SPEED = 0.05  # speeds this close, relatively, count as constant
MIN_SAMPLES = 4  # fewest samples that can show whether a swing is eased
ANGLE_TOUCH = 0.5  # degrees an angle may pass its limit
STILL = 0.1  # a smaller step, in degrees, is jitter
MIN_SWING = 5  # smallest range, in degrees, that counts as a swing

def _hinge_gap(box, hinge):
    """Horizontal distance from the hinge to the nearer side edge: an end of the box's longer
    horizontal axis, across its thickness."""
    a, b = (0, 2) if box["max"][0] - box["min"][0] >= box["max"][2] - box["min"][2] else (2, 0)
    off = max(0, box["min"][b] - hinge[b], hinge[b] - box["max"][b])
    return math.hypot(min(abs(hinge[a] - box[end][a]) for end in ("min", "max")), off)

def _movements(steps):
    """Runs of moving (turn, dt) steps, split at still steps and reversals."""
    runs, last = [], 0
    for turn, dt in steps:
        way = 0 if abs(turn) < STILL - 1e-9 else 1 if turn > 0 else -1
        if way and way != last:
            runs.append([])
        if way:
            runs[-1].append((abs(turn), dt))
        last = way
    return runs

def _constant_speed(steps):
    """The speed of the first movement that is not eased, or None. A movement of 5 or more steps
    loses its first and last, which may be partial. Short movements are judged pooled."""
    runs = _movements(steps)
    judged = [r[1:-1] if len(r) >= 5 else r for r in runs if len(r) >= MIN_SAMPLES - 1]
    for run_ in judged or [[step for r in runs for step in r]]:
        speeds = [turn / dt for turn, dt in run_]
        if not speeds:
            continue
        mean = sum(turn for turn, _ in run_) / sum(dt for _, dt in run_)
        if all(abs(v - mean) <= mean * SAME_SPEED + 1e-9 for v in speeds):
            return mean
    return None

def _swing(samples):
    degs = [s["deg"] for s in samples]
    return max(degs) - min(degs) if degs else 0

def check_doors(trace):
    boxes = {p["id"]: p for p in trace.get("props", [])}
    found = []
    for d in trace.get("doors", []):
        ident, samples, (lo, hi) = d["id"], d.get("samples", []), d["limit"]
        def fail(message, value):
            found.append(_finding("doors", ident, message, value))
        gap = _hinge_gap(boxes[ident], d["hinge"])
        if gap > HINGE_REACH + 1e-9:
            fail(f"hinge is {gap:.3f} m from the door's side edge", gap)
        excess, deg = max(((max(lo - s["deg"], s["deg"] - hi), s["deg"]) for s in samples), default=(0, 0))
        if excess > ANGLE_TOUCH + 1e-9:
            fail(f"angle {deg:g} is outside the limit {lo:g} to {hi:g}", deg)
        first = {}
        for o in d.get("overlaps", []):
            first.setdefault(o["with"], o["deg"])
        for other, deg in first.items():
            fail(f"overlaps {other!r} at {deg:g} degrees", deg)
        steps = [(b["deg"] - a["deg"], b["t"] - a["t"]) for a, b in zip(samples, samples[1:])]
        step = max((abs(turn) for turn, _ in steps), default=0)
        if step > MAX_STEP + 1e-9:
            fail(f"jumps {step:g} degrees between two samples", step)
        if len(samples) >= MIN_SAMPLES and _swing(samples) >= MIN_SWING - 1e-9:
            speed = _constant_speed(steps)
            if speed is not None:
                fail(f"moves at a constant speed, {speed:g} degrees per second (not eased)", speed)
    return found

def _has_swings(trace):
    """Every door was recorded, with enough samples and a real swing."""
    swung = {d["id"] for d in trace.get("doors", [])
             if len(d.get("samples", [])) >= MIN_SAMPLES and _swing(d["samples"]) >= MIN_SWING - 1e-9}
    ids = {p["id"] for p in trace.get("props", []) if p.get("role") == "door"}
    return bool(ids) and ids <= swung

FLAME_RISE = 0.10  # highest a flame may start above the top of its fuel, in metres
LIGHT_REACH = 0.5  # farthest a flame's light may be from the flame's origin, in metres

def check_fire(trace):
    boxes = {p["id"]: p for p in trace.get("props", [])}
    found = []
    for f in trace.get("flames", []):
        ident, origin, box = f["id"], f["origin"], boxes[f["fuel"]]
        def fail(message, value):
            found.append(_finding("fire", ident, message, value))
        x, y, z = origin
        side = math.hypot(*(max(0, box["min"][i] - origin[i], origin[i] - box["max"][i]) for i in (0, 2)))
        if side > 1e-9:
            fail(f"starts {side:.3f} m beside its fuel {f['fuel']!r}", side)
        under = (box["min"][1] + box["max"][1]) / 2 - y
        if under > 1e-9:
            fail(f"starts {under:.3f} m below the middle of its fuel {f['fuel']!r}", under)
        over = y - box["max"][1]
        if over > FLAME_RISE + 1e-9:
            fail(f"starts {over:.3f} m above the top of its fuel {f['fuel']!r}", over)
        if "light" in f:
            far = math.dist(origin, f["light"])
            if far > LIGHT_REACH + 1e-9:
                fail(f"its light is {far:.3f} m from the flame", far)
    return found

def _has_flames(trace):
    """There are flames, and every prop with role fire has one with its id."""
    lit = {f["id"] for f in trace.get("flames", [])}
    return bool(lit) and {p["id"] for p in trace.get("props", []) if p.get("role") == "fire"} <= lit

# Contract: the "feet" joints are sole positions, and "root" is the character's body origin (not the
# hip bone); recorders must write them that way.
PLANT = 0.05  # a foot this close to the ground, or closer, is on it
PLANT_RISE = 0.2  # a planted foot moves up or down no faster than this, in metres per second
SINK = 0.02  # deepest a foot may go below the ground, in metres
SLIDE_SPEED = 0.15  # fastest a planted foot may move along the ground, in metres per second
HANG_TIME = 0.5  # longest both feet may be off the ground with the root at one height, in seconds
ROOT_RANGE = 0.1  # root heights within this range, in metres, count as one height
ROOT_SPEED = 12  # a root faster than this, in metres per second, was teleported or respawned
POSE_SPEED = 12  # fastest a joint may move relative to the root, in metres per second

def _grounds(frame, ground):
    """The ground under each foot, in "feet" order, or None when the frame says it is unknown."""
    g = frame.get("ground", ground)
    if g is None:
        return None
    return g if isinstance(g, list) else (g, g)

def _warped(a, b):
    return math.dist(a["root"], b["root"]) / (b["t"] - a["t"]) > ROOT_SPEED + 1e-9

def _hang_time(frames, feet, ground):
    """Longest stretch, in seconds, with both feet off the ground and the root at one height."""
    best, window = 0, []  # (t, root height) of the latest airborne frames
    for i, f in enumerate(frames):
        if i and _warped(frames[i - 1], f):
            window = []
        under = _grounds(f, ground)
        if under is None or any(f["joints"][name][1] - g <= PLANT + 1e-9 for name, g in zip(feet, under)):
            window = []
            continue
        window.append((f["t"], f["root"][1]))
        while max(y for _, y in window) - min(y for _, y in window) > ROOT_RANGE + 1e-9:
            window.pop(0)
        best = max(best, f["t"] - window[0][0])
    return best

def check_motion(trace):
    ground, found = trace.get("ground"), []
    for c in trace.get("characters", []):
        frames, feet, limits = c.get("frames", []), c["feet"], c.get("limits", {})
        worst = {}  # (kind, joint): (size, message, value); one finding each
        def fail(kind, joint, size, message, value):
            if (kind, joint) not in worst or size > worst[kind, joint][0]:
                worst[kind, joint] = size, message, value
        for f in frames:
            for name, g in zip(feet, _grounds(f, ground) or ()):  # unknown floor: nothing
                depth = g - f["joints"][name][1]
                if depth > SINK + 1e-9:
                    fail("sink", name, depth, f"foot {name!r} goes {depth:.3f} m below the ground", depth)
            for joint, deg in f.get("angles", {}).items():
                if joint in limits:
                    lo, hi = limits[joint]
                    excess = max(lo - deg, deg - hi)
                    if excess > 1e-9:
                        fail("angle", joint, excess,
                             f"joint {joint!r} at {deg:g} degrees is outside {lo:g} to {hi:g}", deg)
        for a, b in zip(frames, frames[1:]):
            if _warped(a, b):
                continue
            dt = b["t"] - a["t"]
            under = _grounds(a, ground), _grounds(b, ground)
            for name, ga, gb in zip(feet, *under) if None not in under else ():
                p, q = a["joints"][name], b["joints"][name]
                speed = math.hypot(q[0] - p[0], q[2] - p[2]) / dt
                planted = (max(p[1] - ga, q[1] - gb) <= PLANT + 1e-9
                           and abs(q[1] - p[1]) / dt <= PLANT_RISE + 1e-9)
                if planted and speed > SLIDE_SPEED + 1e-9:
                    fail("slide", name, speed, f"planted foot {name!r} slides at {speed:.2f} m/s", speed)
            for joint, q in b["joints"].items():
                if joint in a["joints"]:
                    speed = math.dist([v - r for v, r in zip(a["joints"][joint], a["root"])],
                                      [v - r for v, r in zip(q, b["root"])]) / dt
                    if speed > POSE_SPEED + 1e-9:
                        fail("jump", joint, speed,
                             f"joint {joint!r} jumps at {speed:.1f} m/s relative to the root", speed)
        hang = _hang_time(frames, feet, ground)
        if hang > HANG_TIME + 1e-9:
            fail("float", None, hang,
                 f"floats: both feet off the ground for {hang:.2f} s at one root height", hang)
        found += [_finding("motion", c["id"], message, value) for _, message, value in worst.values()]
    return found

def _has_frames(trace):
    chars = trace.get("characters", [])
    return bool(chars) and all(
        len(c.get("frames", [])) >= 2
        and all(_grounds(f, trace["ground"]) is not None for f in c["frames"])
        and set(c.get("limits", {})) <= {j for f in c["frames"] for j in f.get("angles", {})}
        for c in chars)

# name: (check, did the trace hold enough to test everything it covers)
CHECKS = {"floating": (check_floating, _has_anchored), "drift": (check_drift, _has_motion),
          "doors": (check_doors, _has_swings),
          "fire": (check_fire, _has_flames), "motion": (check_motion, _has_frames)}

def run(trace):
    result = {}
    for name, (check, tested) in CHECKS.items():
        findings = check(trace)
        whole = name not in trace.get("incomplete", {}) and tested(trace)
        status = "FAIL" if findings else "PASS" if whole else "NOT TESTED"
        result[name] = {"status": status, "findings": findings}
    return result

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("trace")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        trace = load(args.trace)
        result = run(trace)
    except TraceError as e:
        print(f"bad trace: {e}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for name, r in result.items():
            print(f"{name}: {r['status']}")
            if name in trace.get("incomplete", {}):
                print(f"  incomplete: {trace['incomplete'][name]!r}")
            for f in r["findings"]:
                print(f"  {f['id']!r}: {f['message']}")
    if all(r["status"] == "NOT TESTED" for r in result.values()):
        # stderr under --json, so that stdout stays valid JSON
        print("nothing tested", file=sys.stderr if args.json else sys.stdout)
        return 1
    return 1 if any(r["findings"] for r in result.values()) else 0

if __name__ == "__main__":
    sys.exit(main())
