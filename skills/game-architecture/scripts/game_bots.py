"""Reference implementations for player-like bots: skill profiles, human-like aiming, path following
with stuck detection, target memory. A bot produces the same input command a player would."""
import math
from game_systems import smooth_exp, utility_choose, curve_linear

# reaction: seconds before reacting to a new target; turn_rate: max degrees/second;
# aim_error: degrees of error on a still target; tracking: extra error per degree/second of target motion;
# burst: shots before a pause; memory: seconds a lost target is remembered.
SKILLS = {
    'easy':   {'reaction': 0.60, 'turn_rate': 140, 'aim_error': 5.0, 'tracking': 0.10, 'burst': 3, 'memory': 3.0, 'fov': 90},
    'normal': {'reaction': 0.35, 'turn_rate': 260, 'aim_error': 2.5, 'tracking': 0.05, 'burst': 5, 'memory': 6.0, 'fov': 100},
    'hard':   {'reaction': 0.22, 'turn_rate': 420, 'aim_error': 1.0, 'tracking': 0.02, 'burst': 8, 'memory': 10.0, 'fov': 110},
}
def lerp_skill(level):
    """Continuous difficulty 0..1 between easy and hard, for adaptive difficulty."""
    a, b = SKILLS['easy'], SKILLS['hard']; t = max(0.0, min(1.0, level))
    return {k: a[k] + (b[k] - a[k]) * t for k in a}
def angle_diff(a, b): return (a - b + 180) % 360 - 180

class AimModel:
    """Human-like aim in degrees (yaw, pitch). Waits out a reaction time when the target changes,
    turns with limited speed and a soft landing, and aims at a point offset by an error that is
    re-rolled a few times per second and grows with the target's angular speed."""
    def __init__(self, skill, rng, yaw=0.0, pitch=0.0):
        self.skill, self.rng, self.yaw, self.pitch = skill, rng, yaw, pitch
        self.target_id, self.seen_for, self.error, self.error_timer = None, 0.0, (0.0, 0.0), 0.0
    def update(self, target_id, target_yaw, target_pitch, target_angular_speed, dt):
        """Returns (yaw_delta, pitch_delta) for this frame: feed them to the look input."""
        if target_id != self.target_id: self.target_id, self.seen_for, self.error_timer = target_id, 0.0, 0.0
        if target_id is None: return 0.0, 0.0
        self.seen_for += dt
        if self.seen_for < self.skill['reaction']: return 0.0, 0.0
        self.error_timer -= dt
        if self.error_timer <= 0:
            size = self.skill['aim_error'] + self.skill['tracking'] * target_angular_speed
            a, r = self.rng.uniform(0, 2 * math.pi), size * math.sqrt(self.rng.random())
            self.error = (math.cos(a) * r, math.sin(a) * r * 0.6); self.error_timer = self.rng.uniform(0.2, 0.4)
        dy = angle_diff(target_yaw + self.error[0], self.yaw); dp = target_pitch + self.error[1] - self.pitch
        dist = math.hypot(dy, dp)
        if dist < 1e-9: return 0.0, 0.0
        step = min(dist - smooth_exp(dist, 0.0, 12.0, dt), self.skill['turn_rate'] * dt)   # ease in, capped speed
        sy, sp = dy / dist * step, dp / dist * step
        self.yaw = (self.yaw + sy + 180) % 360 - 180; self.pitch = max(-89.0, min(89.0, self.pitch + sp))
        return sy, sp
    def off_target(self, target_yaw, target_pitch): return math.hypot(angle_diff(target_yaw, self.yaw), target_pitch - self.pitch)
    def ready_to_fire(self, target_yaw, target_pitch, tolerance=2.0):
        return self.target_id is not None and self.seen_for >= self.skill['reaction'] and self.off_target(target_yaw, target_pitch) <= tolerance

class BurstFire:
    """Fires in bursts with pauses, like a player controlling recoil."""
    def __init__(self, skill, shot_interval=0.1, pause=0.35): self.n, self.left, self.cool, self.interval, self.pause = skill['burst'], skill['burst'], 0.0, shot_interval, pause
    def update(self, want_fire, dt):
        self.cool -= dt
        if not want_fire: self.left = self.n; return False
        if self.cool > 0: return False
        if self.left <= 0: self.left = self.n; self.cool = self.pause; return False
        self.left -= 1; self.cool = self.interval; return True

class PathFollower:
    """Follows waypoints (x, z) and notices when it stops making progress."""
    def __init__(self, path, reach=0.5, stuck_time=1.0, stuck_distance=0.3):
        self.path, self.i, self.reach, self.stuck_time, self.stuck_distance = list(path), 0, reach, stuck_time, stuck_distance
        self.anchor, self.timer = None, 0.0
    def update(self, pos, dt):
        """Returns ('move', direction), ('arrived', None) or ('stuck', None): on stuck, repath or jump."""
        while self.i < len(self.path) and math.dist(pos, self.path[self.i]) <= self.reach: self.i += 1
        if self.i >= len(self.path): return 'arrived', None
        if self.anchor is None or math.dist(pos, self.anchor) > self.stuck_distance: self.anchor, self.timer = pos, 0.0
        else:
            self.timer += dt
            if self.timer >= self.stuck_time: self.timer = 0.0; return 'stuck', None
        tx, tz = self.path[self.i]; d = math.dist(pos, (tx, tz))
        return 'move', ((tx - pos[0]) / d, (tz - pos[1]) / d)

class TargetMemory:
    """What the bot believes about enemies: last seen position with confidence that fades.
    Bots act on this, never on true positions they could not have sensed."""
    def __init__(self, memory): self.memory, self.records = memory, {}
    def see(self, enemy, pos, now): self.records[enemy] = (pos, now)
    def believed(self, now):
        """{enemy: (last_seen_pos, confidence 0..1)}; forgotten enemies are dropped."""
        self.records = {e: r for e, r in self.records.items() if now - r[1] <= self.memory}
        return {e: (p, 1 - (now - t) / self.memory) for e, (p, t) in self.records.items()}

GOALS = [
    ('retreat',   [lambda c: 1 - curve_linear(c['health'], 0.15, 0.5), lambda c: c['threat']]),
    ('engage',    [lambda c: c['threat'], lambda c: curve_linear(c['health'], 0.1, 0.6), lambda c: curve_linear(c['ammo'], 0.0, 0.3)]),
    ('resupply',  [lambda c: 1 - curve_linear(min(c['ammo'], c['health']), 0.2, 0.7), lambda c: 1 - c['threat'] * 0.7]),
    ('objective', [lambda c: 0.55 + 0.45 * c['objective_urgency'], lambda c: 1 - c['threat'] * 0.5]),
    ('hunt',      [lambda c: c['last_seen_confidence'], lambda c: 1 - c['threat']]),
    ('roam',      [lambda c: 0.2]),
]
def choose_goal(context, noise=None):
    """context keys, all 0..1: health, ammo, threat (visible danger), objective_urgency, last_seen_confidence."""
    return utility_choose(GOALS, context, noise)[0]

def bot_command(move_dir, facing_yaw, look_delta, fire=False, jump=False):
    """The same command structure a player's input produces: movement relative to facing
    (x right, y forward), look deltas in degrees, buttons. Bots must go through the same
    movement, weapon and network code as players."""
    if move_dir is None: mx = my = 0.0
    else:
        yaw = math.radians(facing_yaw); fx, fz = math.sin(yaw), math.cos(yaw)       # yaw 0 faces +z
        mx = move_dir[0] * fz - move_dir[1] * fx; my = move_dir[0] * fx + move_dir[1] * fz
    return {'move': (mx, my), 'look': look_delta, 'fire': fire, 'jump': jump}
