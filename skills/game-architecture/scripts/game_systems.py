"""Reference implementations for game AI, procedural generation, camera and input, saves and
netcode helpers. Plain Python, engine independent: port the idea, keep the tests. Run selftest.py."""
import heapq, json, math, os, zlib
from collections import deque

# ================= random numbers =================
class Pcg32:
    """PCG-XSH-RR 64/32 (O'Neill). Same seed gives the same sequence on every platform and language,
    which engine or language built-in generators do not promise. One generator per purpose
    (level, loot, effects) so that cosmetic draws never shift gameplay results."""
    M = 6364136223846793005; MASK = (1 << 64) - 1
    def __init__(self, seed=42, stream=54):
        self.state, self.inc = 0, ((stream << 1) | 1) & self.MASK
        self.next_u32(); self.state = (self.state + seed) & self.MASK; self.next_u32()
    def next_u32(self):
        old = self.state; self.state = (old * self.M + self.inc) & self.MASK
        x = (((old >> 18) ^ old) >> 27) & 0xffffffff; r = old >> 59
        return ((x >> r) | (x << ((-r) & 31))) & 0xffffffff
    def random(self): return self.next_u32() / 4294967296.0                    # [0, 1)
    def uniform(self, a, b): return a + (b - a) * self.random()
    def below(self, n):                                                         # unbiased integer in [0, n)
        limit = 4294967296 - 4294967296 % n
        while True:
            v = self.next_u32()
            if v < limit: return v % n
    def choice(self, items, weights=None):
        if weights is None: return items[self.below(len(items))]
        t = self.random() * sum(weights)
        for item, w in zip(items, weights):
            t -= w
            if t < 0: return item
        return items[-1]
    def shuffle(self, items):                                                   # Fisher-Yates
        for i in range(len(items) - 1, 0, -1):
            j = self.below(i + 1); items[i], items[j] = items[j], items[i]

def hash2(x, y, seed=0):
    """Integer lattice hash -> [0, 1). Stateless: any cell can be asked in any order (infinite worlds)."""
    h = (x * 374761393 + y * 668265263 + seed * 2147483647) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffffffff) / 4294967296.0
def value_noise(x, y, seed=0):
    x0, y0 = math.floor(x), math.floor(y); fx, fy = x - x0, y - y0
    u, v = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = hash2(x0, y0, seed), hash2(x0 + 1, y0, seed)
    c, d = hash2(x0, y0 + 1, seed), hash2(x0 + 1, y0 + 1, seed)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v
def fbm(x, y, octaves=5, lacunarity=2.0, gain=0.5, seed=0):
    """Fractal sum of noise in [0, 1): terrain height, cloud density, resource richness."""
    total = norm = 0.0; amp, freq = 1.0, 1.0
    for o in range(octaves):
        total += amp * value_noise(x * freq, y * freq, seed + o); norm += amp; amp *= gain; freq *= lacunarity
    return total / norm

# ================= procedural levels =================
def flood(grid, start, passable=0):
    """Cells reachable from start (4-connected). Use to prove a generated level can be completed."""
    h, w = len(grid), len(grid[0]); seen = {start}; queue = deque([start])
    while queue:
        x, y = queue.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h and grid[ny][nx] == passable and (nx, ny) not in seen:
                seen.add((nx, ny)); queue.append((nx, ny))
    return seen
def caves(w, h, rng, fill=0.45, steps=4):
    """Cellular-automaton cave: 1 = wall, 0 = floor. Only the largest connected floor region is kept."""
    g = [[1 if x in (0, w - 1) or y in (0, h - 1) or rng.random() < fill else 0 for x in range(w)] for y in range(h)]
    for _ in range(steps):
        g = [[1 if x in (0, w - 1) or y in (0, h - 1) or
              sum(g[y + dy][x + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)) >= 5 else 0
              for x in range(w)] for y in range(h)]
    regions, seen = [], set()
    for y in range(h):
        for x in range(w):
            if g[y][x] == 0 and (x, y) not in seen:
                r = flood(g, (x, y)); seen |= r; regions.append(r)
    keep = max(regions, key=len) if regions else set()
    return [[0 if (x, y) in keep else 1 for x in range(w)] for y in range(h)]
def bsp_rooms(w, h, rng, min_size=6):
    """Binary space partition dungeon. Returns (grid, rooms); rooms are (x, y, w, h). Sibling
    areas are joined by L-shaped corridors, so every room is reachable."""
    grid = [[1] * w for _ in range(h)]; rooms = []
    def carve(x0, y0, x1, y1):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            for x in range(min(x0, x1), max(x0, x1) + 1): grid[y][x] = 0
    def split(x, y, rw, rh):
        can_v, can_h = rw >= 2 * min_size, rh >= 2 * min_size
        if not (can_v or can_h):
            w2, h2 = 3 + rng.below(rw - 4), 3 + rng.below(rh - 4)
            rx, ry = x + 1 + rng.below(rw - w2 - 1), y + 1 + rng.below(rh - h2 - 1)
            carve(rx, ry, rx + w2 - 1, ry + h2 - 1); rooms.append((rx, ry, w2, h2))
            return rx + w2 // 2, ry + h2 // 2
        if can_v and (not can_h or rw >= rh):
            cut = min_size + rng.below(rw - 2 * min_size + 1); a = split(x, y, cut, rh); b = split(x + cut, y, rw - cut, rh)
        else:
            cut = min_size + rng.below(rh - 2 * min_size + 1); a = split(x, y, rw, cut); b = split(x, y + cut, rw, rh - cut)
        carve(a[0], a[1], b[0], a[1]); carve(b[0], a[1], b[0], b[1])
        return a
    split(0, 0, w, h)
    return grid, rooms
def poisson_disk(w, h, radius, rng, tries=30):
    """Bridson's algorithm: random points no closer than radius. Natural-looking placement of
    trees, props, pickups and spawn points."""
    cell = radius / math.sqrt(2); gw, gh = int(w / cell) + 1, int(h / cell) + 1
    cells = {}; first = (rng.uniform(0, w), rng.uniform(0, h)); points, active = [first], [first]
    cells[(int(first[0] / cell), int(first[1] / cell))] = first
    while active:
        i = rng.below(len(active)); px, py = active[i]
        for _ in range(tries):
            a, d = rng.uniform(0, 2 * math.pi), rng.uniform(radius, 2 * radius)
            x, y = px + math.cos(a) * d, py + math.sin(a) * d
            if not (0 <= x < w and 0 <= y < h): continue
            cx, cy = int(x / cell), int(y / cell)
            if all(math.hypot(x - q[0], y - q[1]) >= radius
                   for q in (cells.get((cx + dx, cy + dy)) for dx in range(-2, 3) for dy in range(-2, 3)) if q):
                cells[(cx, cy)] = (x, y); points.append((x, y)); active.append((x, y)); break
        else:
            active[i] = active[-1]; active.pop()
    return points
DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))
def adjacency_from_sample(sample):
    """Learn which tile may sit next to which from an example grid. Returns {(tile, dir): {tiles}}."""
    allowed = {}; h, w = len(sample), len(sample[0])
    for y in range(h):
        for x in range(w):
            for d, (dx, dy) in enumerate(DIRS):
                if 0 <= x + dx < w and 0 <= y + dy < h:
                    allowed.setdefault((sample[y][x], d), set()).add(sample[y + dy][x + dx])
    return allowed
def wave_function_collapse(w, h, tiles, allowed, rng, weights=None, attempts=50):
    """Simple tiled WFC: fill a grid so that every neighbour pair is allowed. Returns a grid or None."""
    weights = weights or {t: 1.0 for t in tiles}
    for _ in range(attempts):
        cells = [[set(tiles) for _ in range(w)] for _ in range(h)]; ok = True
        while ok:
            open_cells = [(len(cells[y][x]), x, y) for y in range(h) for x in range(w) if len(cells[y][x]) > 1]
            if not open_cells: return [[next(iter(c)) for c in row] for row in cells]
            lowest = min(c[0] for c in open_cells)
            _, x, y = rng.choice([c for c in open_cells if c[0] == lowest])       # fewest options first
            options = sorted(cells[y][x]); cells[y][x] = {rng.choice(options, [weights[t] for t in options])}
            stack = [(x, y)]
            while stack and ok:                                                  # propagate the constraint
                cx, cy = stack.pop()
                for d, (dx, dy) in enumerate(DIRS):
                    nx, ny = cx + dx, cy + dy
                    if not (0 <= nx < w and 0 <= ny < h): continue
                    can = set().union(*(allowed.get((t, d), set()) for t in cells[cy][cx]))
                    new = cells[ny][nx] & can
                    if not new: ok = False; break                                # contradiction: restart
                    if new != cells[ny][nx]: cells[ny][nx] = new; stack.append((nx, ny))
    return None

# ================= AI =================
def can_see(eye, facing, target, fov_deg, view_range, line_clear=None):
    """Sight test in the ground plane (x, z): range, then cone, then the expensive ray last."""
    dx, dz = target[0] - eye[0], target[1] - eye[1]; dist = math.hypot(dx, dz)
    if dist > view_range: return False
    if dist > 1e-6:
        f = math.hypot(*facing)
        if (dx * facing[0] + dz * facing[1]) / (dist * f) < math.cos(math.radians(fov_deg) / 2): return False
    return line_clear(eye, target) if line_clear else True
def awareness(level, sees, dt, gain=1.0, decay=0.3):
    """Detection meter 0..1: fills while the target is seen, drains slowly after (gives the player a chance)."""
    return max(0.0, min(1.0, level + (gain if sees else -decay) * dt))
def utility_choose(options, context, noise=None):
    """Utility AI. options: [(name, [consideration functions -> 0..1])]. The score is the product of
    the considerations, compensated so that options with more considerations are not punished."""
    best, best_score = None, 0.0
    for name, considerations in options:
        score = 1.0
        for c in considerations:
            score *= max(0.0, min(1.0, c(context)))
            if score == 0: break
        score = score ** (1 / len(considerations)) if considerations else 0.0
        if noise: score *= 1 + noise()
        if score > best_score: best, best_score = name, score
    return best, best_score
def curve_linear(x, lo, hi): return max(0.0, min(1.0, (x - lo) / (hi - lo)))
def curve_logistic(x, mid, steep): return 1 / (1 + math.exp(-steep * (x - mid)))
SUCCESS, FAILURE, RUNNING = 'success', 'failure', 'running'
def sequence(*children):
    """Behaviour tree node: runs children in order until one does not succeed."""
    def tick(ctx):
        for child in children:
            status = child(ctx)
            if status != SUCCESS: return status
        return SUCCESS
    return tick
def selector(*children):
    """Behaviour tree node: tries children in order until one does not fail (priority list)."""
    def tick(ctx):
        for child in children:
            status = child(ctx)
            if status != FAILURE: return status
        return FAILURE
    return tick
def goap_plan(state, goal, actions, limit=10000):
    """Goal-oriented action planning: cheapest action list that makes `goal` true. state and goal
    are dicts; actions: [(name, preconditions, effects, cost)]. Uniform-cost search; None if no plan."""
    start = frozenset(state.items()); queue = [(0.0, 0, start, [])]; seen = {start: 0.0}; n = 0
    while queue and n < limit:
        cost, _, s, plan = heapq.heappop(queue); d = dict(s)
        if all(d.get(k) == v for k, v in goal.items()): return plan
        for name, pre, eff, c in actions:
            if all(d.get(k) == v for k, v in pre.items()):
                nd = dict(d); nd.update(eff); ns = frozenset(nd.items())
                if seen.get(ns, math.inf) > cost + c:
                    n += 1; seen[ns] = cost + c; heapq.heappush(queue, (cost + c, n, ns, plan + [name]))
    return None
def seek(pos, vel, target, max_speed, max_accel):
    """Steering: acceleration (x, z) towards a target at full speed."""
    dx, dz = target[0] - pos[0], target[1] - pos[1]; d = math.hypot(dx, dz) or 1e-9
    ax, az = dx / d * max_speed - vel[0], dz / d * max_speed - vel[1]
    a = math.hypot(ax, az)
    return (ax / a * max_accel, az / a * max_accel) if a > max_accel else (ax, az)
def arrive(pos, vel, target, max_speed, max_accel, slow_radius):
    """Steering: like seek, but slows inside slow_radius so the agent stops on the target."""
    dx, dz = target[0] - pos[0], target[1] - pos[1]; d = math.hypot(dx, dz)
    if d < 1e-6: return (-vel[0], -vel[1])
    speed = max_speed * min(1.0, d / slow_radius)
    ax, az = dx / d * speed - vel[0], dz / d * speed - vel[1]
    a = math.hypot(ax, az)
    return (ax / a * max_accel, az / a * max_accel) if a > max_accel else (ax, az)
def separation(pos, neighbours, radius):
    """Steering: push away from neighbours closer than radius, stronger when nearer."""
    fx = fz = 0.0
    for n in neighbours:
        dx, dz = pos[0] - n[0], pos[1] - n[1]; d = math.hypot(dx, dz)
        if 1e-6 < d < radius: fx += dx / d * (radius - d) / radius; fz += dz / d * (radius - d) / radius
    return fx, fz
def intercept_time(shooter, target, target_vel, projectile_speed):
    """Time at which a constant-speed projectile fired now can meet a target moving at constant velocity.
    Aim at target + target_vel * t. None if it cannot be reached."""
    r = [t - s for t, s in zip(target, shooter)]
    a = sum(v * v for v in target_vel) - projectile_speed ** 2
    b = 2 * sum(p * v for p, v in zip(r, target_vel)); c = sum(p * p for p in r)
    if abs(a) < 1e-9: return -c / b if b < 0 else None
    disc = b * b - 4 * a * c
    if disc < 0: return None
    roots = [t for t in ((-b - math.sqrt(disc)) / (2 * a), (-b + math.sqrt(disc)) / (2 * a)) if t > 0]
    return min(roots) if roots else None
def launch_angles(speed, distance, height, gravity=9.81):
    """Elevation angles (low, high) in radians to hit a point `distance` away and `height` above. None if out of range."""
    disc = speed ** 4 - gravity * (gravity * distance ** 2 + 2 * height * speed ** 2)
    if disc < 0: return None
    return (math.atan2(speed ** 2 - math.sqrt(disc), gravity * distance), math.atan2(speed ** 2 + math.sqrt(disc), gravity * distance))
def cover_score(cover, self_pos, threat_pos, blocked, max_dist=20.0):
    """Rates a cover point 0..1: must block the threat's line of fire; nearer to us and not too
    near the threat is better. blocked(a, b) -> True if geometry stops a shot from a to b."""
    if not blocked(threat_pos, cover): return 0.0
    near = 1 - min(math.dist(self_pos, cover) / max_dist, 1.0)
    safe = min(math.dist(threat_pos, cover) / (max_dist / 2), 1.0)
    return 0.6 * near + 0.4 * safe

# ================= camera and input =================
def radial_deadzone(x, y, inner=0.2, outer=0.95):
    """Stick deadzone on the vector length, rescaled so output starts at 0 just outside the inner zone.
    Per-axis deadzones make diagonals snap to the axes."""
    m = math.hypot(x, y)
    if m <= inner: return 0.0, 0.0
    s = min((m - inner) / (outer - inner), 1.0) / m
    return x * s, y * s
def response_curve(v, exponent=2.0): return math.copysign(abs(v) ** exponent, v)   # fine aim near centre
def smooth_exp(current, target, rate, dt):
    """Frame-rate independent smoothing. `lerp(current, target, 0.1)` per frame is not: use this."""
    return target + (current - target) * math.exp(-rate * dt)
def spring_damped(x, v, goal, frequency, damping_ratio, dt):
    """Second-order follow (camera, UI motion). damping_ratio 1 = no overshoot, < 1 = bouncy. Stable for any dt."""
    w = 2 * math.pi * frequency; f = 1 + 2 * dt * damping_ratio * w; ww = w * w
    det = f + dt * dt * ww
    nx = (f * x + dt * v + dt * dt * ww * goal) / det
    nv = (v + dt * ww * (goal - x)) / det
    return nx, nv
def hfov_to_vfov(hfov_deg, aspect): return math.degrees(2 * math.atan(math.tan(math.radians(hfov_deg) / 2) / aspect))
def vfov_to_hfov(vfov_deg, aspect): return math.degrees(2 * math.atan(math.tan(math.radians(vfov_deg) / 2) * aspect))
def cm_per_360(dpi, degrees_per_count): return 360 / degrees_per_count / dpi * 2.54   # mouse travel for a full turn
def zoom_sensitivity(base, hip_vfov_deg, zoom_vfov_deg):
    """Scale look sensitivity when zoomed so the same hand motion moves the same distance on screen."""
    return base * math.tan(math.radians(zoom_vfov_deg) / 2) / math.tan(math.radians(hip_vfov_deg) / 2)
def camera_arm(pivot, direction, length, hit_distance, radius=0.2, min_length=0.3):
    """Third-person boom: pull the camera in front of whatever the sphere cast from the pivot hits."""
    d = length if hit_distance is None else max(min_length, min(length, hit_distance - radius))
    return tuple(p + c * d for p, c in zip(pivot, direction)), d
class InputBuffer:
    """Remembers a press for a short time so an action pressed slightly early still happens."""
    def __init__(self, window=0.1): self.window, self.t = window, {}
    def press(self, action, now): self.t[action] = now
    def consume(self, action, now):
        if now - self.t.get(action, -math.inf) <= self.window: del self.t[action]; return True
        return False

# ================= saves =================
def migrate(data, migrations, latest):
    """Upgrade old saves step by step. migrations: {from_version: function(data) -> data}."""
    v = data.get('version', 0)
    if v > latest: raise ValueError('save is from a newer game version')
    while v < latest:
        data = migrations[v](data); v += 1; data['version'] = v
    return data
def save_atomic(path, data):
    """Write so that a crash or power loss never leaves a half-written save: temp file, flush to disk,
    rename over the old one (atomic on the same volume), previous file kept as .bak."""
    body = json.dumps(data, separators=(',', ':'), sort_keys=True).encode()
    blob = b'%08x\n' % zlib.crc32(body) + body
    tmp = path + '.tmp'
    with open(tmp, 'wb') as f: f.write(blob); f.flush(); os.fsync(f.fileno())
    if os.path.exists(path): os.replace(path, path + '.bak')
    os.replace(tmp, path)
def load_checked(path):
    """Load a save, falling back to the backup if the main file is missing or damaged. Returns (data, source)."""
    for candidate, source in ((path, 'main'), (path + '.bak', 'backup')):
        try:
            with open(candidate, 'rb') as f: head, body = f.read().split(b'\n', 1)
            if int(head, 16) == zlib.crc32(body): return json.loads(body), source
        except (OSError, ValueError): pass
    return None, 'none'

# ================= netcode helpers =================
def quantize(value, lo, hi, bits):
    """Float -> integer of `bits` bits for the wire. Error is at most (hi-lo)/(2^bits-1)/2."""
    steps = (1 << bits) - 1
    return round((min(max(value, lo), hi) - lo) / (hi - lo) * steps)
def dequantize(q, lo, hi, bits): return lo + q / ((1 << bits) - 1) * (hi - lo)
def quat_pack(q, bits=10):
    """Smallest-three: send the index of the largest component and the other three (each within
    +-1/sqrt(2)). 2 + 3*bits bits instead of 128."""
    i = max(range(4), key=lambda k: abs(q[k])); sign = 1 if q[i] >= 0 else -1; r = math.sqrt(.5)
    return i, tuple(quantize(q[k] * sign, -r, r, bits) for k in range(4) if k != i)
def quat_unpack(i, packed, bits=10):
    r = math.sqrt(.5); three = [dequantize(p, -r, r, bits) for p in packed]
    largest = math.sqrt(max(0.0, 1 - sum(c * c for c in three))); three.insert(i, largest)
    return tuple(three)
def delta_encode(prev, cur):
    """Send only fields that changed since the last acknowledged snapshot: (bitmask, values)."""
    mask, values = 0, []
    for i, (a, b) in enumerate(zip(prev, cur)):
        if a != b: mask |= 1 << i; values.append(b)
    return mask, values
def delta_decode(prev, mask, values):
    it = iter(values); return [next(it) if mask >> i & 1 else a for i, a in enumerate(prev)]
def clock_offset(t0, t1, t2, t3):
    """NTP-style. t0 client send, t1 server receive, t2 server send, t3 client receive.
    Returns (server_minus_client_offset, round_trip). Keep the sample with the smallest round trip."""
    return ((t1 - t0) + (t2 - t3)) / 2, (t3 - t0) - (t2 - t1)
def interpolation_delay(snapshot_interval, jitter, safety=1.0):
    """How far in the past to render remote entities so a snapshot is nearly always available."""
    return snapshot_interval * (1 + safety) + 2 * jitter
def bandwidth_kbps(entities, bits_per_entity, snapshot_hz, header_bytes=28 + 12):
    """Downstream per client; header = IPv4 + UDP plus a small protocol header."""
    return (entities * bits_per_entity + header_bytes * 8) * snapshot_hz / 1000
class TokenBucket:
    """Rate limit per client (commands, chat, fire requests): refuse when empty."""
    def __init__(self, rate, burst): self.rate, self.burst, self.tokens, self.t = rate, burst, burst, 0.0
    def allow(self, now, cost=1.0):
        self.tokens = min(self.burst, self.tokens + (now - self.t) * self.rate); self.t = now
        if self.tokens >= cost: self.tokens -= cost; return True
        return False
