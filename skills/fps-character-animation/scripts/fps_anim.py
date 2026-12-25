"""Language-independent reference algorithms for shooter character animation.
Vectors are 3-tuples in glTF space (right-handed, +Y up). Angles in radians, time in seconds."""
import math

def add(a, b): return (a[0]+b[0], a[1]+b[1], a[2]+b[2])
def sub(a, b): return (a[0]-b[0], a[1]-b[1], a[2]-b[2])
def mul(a, s): return (a[0]*s, a[1]*s, a[2]*s)
def dot(a, b): return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def length(a): return math.sqrt(dot(a, a))
def norm(a, fallback=(0.0, 0.0, 1.0)):
    n = length(a)
    return mul(a, 1.0/n) if n > 1e-9 else fallback
def clamp(x, lo, hi): return max(lo, min(hi, x))
def wrap_angle(a): return (a + math.pi) % (2*math.pi) - math.pi

def spring(x, v, goal, halflife, dt):
    """Exact critically damped spring, frame-rate independent for a fixed goal. Returns (x, v)."""
    y = 2.0*math.log(2.0)/max(halflife, 1e-5)
    j0 = x - goal
    j1 = v + j0*y
    e = math.exp(-y*dt)
    return e*(j0 + j1*dt) + goal, e*(v - j1*y*dt)

class Inertializer:
    """Transition without a cross-fade: keep the pose difference at the switch and decay it.
    One instance per scalar channel (position component, or rotation-vector component)."""
    def __init__(self): self.x = 0.0; self.v = 0.0
    def transition(self, src_x, src_v, dst_x, dst_v):
        self.x += src_x - dst_x
        self.v += src_v - dst_v
    def update(self, dst_x, halflife, dt):
        self.x, self.v = spring(self.x, self.v, 0.0, halflife, dt)
        return dst_x + self.x

def two_bone_ik(root, mid, end, target, pole, eps=1e-4):
    """Returns new (mid, end) positions. Bone lengths are preserved; unreachable targets are clamped.
    `pole` is a point the knee or elbow should bend toward."""
    l1, l2 = length(sub(mid, root)), length(sub(end, mid))
    to_t = sub(target, root)
    d = clamp(length(to_t), abs(l1-l2)+eps, l1+l2-eps)
    axis = norm(to_t, norm(sub(end, root)))
    bend = sub(pole, root)
    bend = sub(bend, mul(axis, dot(bend, axis)))
    if length(bend) < 1e-6:
        helper = (1.0, 0.0, 0.0) if abs(axis[0]) < 0.9 else (0.0, 1.0, 0.0)
        bend = cross(axis, helper)
    bend = norm(bend)
    cos_a = clamp((l1*l1 + d*d - l2*l2)/(2*l1*d), -1.0, 1.0)
    new_mid = add(root, add(mul(axis, l1*cos_a), mul(bend, l1*math.sqrt(1-cos_a*cos_a))))
    return new_mid, add(root, mul(axis, d))

def quat_from_to(a, b):
    """Shortest rotation (x,y,z,w) taking direction a to direction b."""
    a, b = norm(a), norm(b)
    c = dot(a, b)
    if c < -0.999999:
        axis = cross((1.0, 0.0, 0.0), a)
        if length(axis) < 1e-6: axis = cross((0.0, 1.0, 0.0), a)
        x, y, z = norm(axis)
        return (x, y, z, 0.0)
    x, y, z = cross(a, b)
    q = (x, y, z, 1.0 + c)
    n = math.sqrt(sum(i*i for i in q))
    return tuple(i/n for i in q)

def rotate(q, v):
    u = q[:3]
    t = mul(cross(u, v), 2.0)
    return add(add(v, mul(t, q[3])), cross(u, t))

def blend_weights_2d(samples, p):
    """Gradient band interpolation over 2D samples, e.g. (strafe, forward) speeds."""
    w = []
    for i, a in enumerate(samples):
        h = 1.0
        for j, b in enumerate(samples):
            if i == j: continue
            ab = (b[0]-a[0], b[1]-a[1])
            l2 = ab[0]**2 + ab[1]**2
            if l2 < 1e-12: continue
            t = ((p[0]-a[0])*ab[0] + (p[1]-a[1])*ab[1])/l2
            h = min(h, 1.0 - t)
        w.append(max(0.0, h))
    s = sum(w)
    return [x/s for x in w] if s > 0 else [1.0/len(samples)]*len(samples)

def advance_phase(phase, weights, durations, rate, dt):
    """One shared normalized gait phase [0,1) so blended clips keep feet in step."""
    d = sum(w*t for w, t in zip(weights, durations))
    return (phase + rate*dt/d) % 1.0 if d > 0 else phase

def play_rate(actual_speed, authored_speed, lo=0.75, hi=1.25):
    """Scale playback to reduce foot sliding; outside lo..hi use another clip."""
    return clamp(actual_speed/authored_speed, lo, hi) if authored_speed > 1e-6 else 1.0

def distribute_angle(angle, shares):
    """Split an aim pitch/yaw over a bone chain (spine, chest, neck)."""
    s = sum(shares)
    return [angle*x/s for x in shares]

def turn_in_place(body_yaw, aim_yaw, limit=math.radians(70)):
    """Feet stay planted until aim leaves +-limit. Returns (body_yaw, upper_body_offset, turning)."""
    off = wrap_angle(aim_yaw - body_yaw)
    if abs(off) <= limit: return body_yaw, off, False
    excess = off - math.copysign(limit, off)
    return wrap_angle(body_yaw + excess), math.copysign(limit, off), True

class FootLock:
    """Hold a planted foot in world space; release smoothly."""
    def __init__(self, release_radius=0.2, halflife=0.06):
        self.locked = None; self.radius = release_radius; self.halflife = halflife
        self.off = [Inertializer(), Inertializer(), Inertializer()]
        self.out = None
    def update(self, anim_pos, contact, dt):
        if self.locked is not None and (not contact or length(sub(anim_pos, self.locked)) > self.radius):
            for i in range(3):
                self.off[i].transition(self.locked[i], 0.0, anim_pos[i], 0.0)
            self.locked = None
        elif self.locked is None and contact and self.out is not None \
                and length(sub(self.out, anim_pos)) < self.radius*0.5:
            self.locked = self.out
            for o in self.off: o.x = o.v = 0.0
        if self.locked is not None:
            self.out = self.locked
        else:
            self.out = tuple(self.off[i].update(anim_pos[i], self.halflife, dt) for i in range(3))
            if contact and length(sub(self.out, anim_pos)) < 1e-3:
                self.locked = self.out
        return self.out

def vfov_from_hfov(hfov, aspect):
    return 2*math.atan(math.tan(hfov/2)/aspect)

def viewmodel_to_world_view(p_view, viewmodel_vfov, world_vfov):
    """Move a view-space point drawn with the weapon FOV (e.g. muzzle) to the position that lands on
    the same screen pixel under the world FOV. Use for tracers, muzzle lights, shell casings."""
    k = math.tan(world_vfov/2)/math.tan(viewmodel_vfov/2)
    return (p_view[0]*k, p_view[1]*k, p_view[2])

def sway(look_rate, gain=0.02, limit=0.06):
    """Weapon lag goal (radians) from camera angular velocity; feed into spring()."""
    return clamp(-look_rate*gain, -limit, limit)

def bob(distance, stride, amp_x=0.01, amp_y=0.015):
    """Head/weapon bob driven by distance travelled, so it matches footsteps. (x, y) offsets."""
    ph = 2*math.pi*distance/(2*stride)
    return amp_x*math.sin(ph), -amp_y*abs(math.cos(ph))
