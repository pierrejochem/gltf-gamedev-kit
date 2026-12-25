"""Language-independent reference algorithms for game systems. Y is up."""
import heapq, math

class FixedStep:
    def __init__(self, dt=1/60, max_frame=0.25): self.dt, self.max_frame, self.acc = dt, max_frame, 0.0
    def advance(self, frame_time):
        """Returns (number of simulation steps, interpolation alpha)."""
        self.acc += min(frame_time, self.max_frame)
        n = 0
        while self.acc >= self.dt - 1e-12: self.acc -= self.dt; n += 1
        return n, max(self.acc, 0.0)/self.dt

def sweep_aabb(pos, half, vel, box_min, box_max):
    """Time of impact in [0,1] of a moving box against a static box, or None. Returns (t, normal)."""
    t_in, t_out, normal = -math.inf, math.inf, (0, 0, 0)
    for i in range(3):
        lo, hi = box_min[i]-half[i], box_max[i]+half[i]      # Minkowski sum
        if abs(vel[i]) < 1e-12:
            if pos[i] <= lo or pos[i] >= hi: return None
            continue
        a, b = (lo-pos[i])/vel[i], (hi-pos[i])/vel[i]
        sign = -1 if vel[i] > 0 else 1
        if a > b: a, b = b, a
        if a > t_in: t_in, normal = a, tuple(sign if k == i else 0 for k in range(3))
        t_out = min(t_out, b)
    if t_in > t_out or t_in < -1e-9 or t_in > 1: return None
    return max(t_in, 0.0), normal

def move_and_slide(pos, half, motion, boxes, iterations=4, skin=1e-4):
    """Kinematic character movement without tunnelling. Returns (position, on_floor)."""
    pos, motion, floor = list(pos), list(motion), False
    for _ in range(iterations):
        if max(map(abs, motion)) < 1e-9: break
        hits = [h for h in (sweep_aabb(pos, half, motion, lo, hi) for lo, hi in boxes) if h]
        if not hits:
            pos = [p+m for p, m in zip(pos, motion)]; break
        t, n = min(hits, key=lambda h: h[0])
        pos = [p + m*t + k*skin for p, m, k in zip(pos, motion, n)]
        rest = [m*(1-t) for m in motion]
        d = sum(r*k for r, k in zip(rest, n))
        motion = [r - k*d for r, k in zip(rest, n)]
        floor = floor or n[1] > 0
    return tuple(pos), floor

def integrate(pos, vel, acc, dt):
    """Semi-implicit Euler: velocity first, then position."""
    vel = tuple(v+a*dt for v, a in zip(vel, acc))
    return tuple(p+v*dt for p, v in zip(pos, vel)), vel

def jump_parameters(height, time_to_apex):
    """Design jumps by feel: returns (gravity, initial upward speed)."""
    g = 2*height/time_to_apex**2
    return g, g*time_to_apex

class SpatialHash:
    def __init__(self, cell): self.cell, self.grid = cell, {}
    def _k(self, x, z): return math.floor(x/self.cell), math.floor(z/self.cell)
    def insert(self, ident, x, z): self.grid.setdefault(self._k(x, z), []).append((ident, x, z))
    def query(self, x, z, radius):
        (x0, z0), (x1, z1) = self._k(x-radius, z-radius), self._k(x+radius, z+radius)
        return [i for cx in range(x0, x1+1) for cz in range(z0, z1+1)
                for i, px, pz in self.grid.get((cx, cz), []) if (px-x)**2+(pz-z)**2 <= radius**2]

def astar(grid, start, goal):
    """grid: list of rows, 0 free, 1 wall. 8-way without corner cutting. Returns cells or None."""
    h, w = len(grid), len(grid[0])
    free = lambda x, y: 0 <= x < w and 0 <= y < h and not grid[y][x]
    def est(a):
        dx, dy = abs(a[0]-goal[0]), abs(a[1]-goal[1])
        return max(dx, dy) + (math.sqrt(2)-1)*min(dx, dy)
    best, came, q = {start: 0.0}, {}, [(est(start), 0.0, start)]
    while q:
        _, g, c = heapq.heappop(q)
        if c == goal:
            path = [c]
            while c in came: c = came[c]; path.append(c)
            return path[::-1]
        if g > best[c]: continue
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                n = (c[0]+dx, c[1]+dy)
                if not (dx or dy) or not free(*n): continue
                if dx and dy and not (free(c[0]+dx, c[1]) and free(c[0], c[1]+dy)): continue
                ng = g + math.hypot(dx, dy)
                if ng < best.get(n, math.inf):
                    best[n], came[n] = ng, c
                    heapq.heappush(q, (ng+est(n), ng, n))
    return None

class History:
    """Server-side lag compensation: positions by time, rewound for hit tests."""
    def __init__(self, keep=1.0): self.keep, self.items = keep, []
    def push(self, t, pos):
        self.items.append((t, pos))
        while len(self.items) > 2 and self.items[1][0] < t-self.keep: self.items.pop(0)
    def at(self, t):
        if t <= self.items[0][0]: return self.items[0][1]
        for (t0, a), (t1, b) in zip(self.items, self.items[1:]):
            if t <= t1:
                u = (t-t0)/(t1-t0)
                return tuple(x+(y-x)*u for x, y in zip(a, b))
        return self.items[-1][1]

def reconcile(server_state, server_seq, pending, apply):
    """Client prediction: drop acknowledged inputs, replay the rest on the server state."""
    pending = [(s, i) for s, i in pending if s > server_seq]
    state = server_state
    for _, inp in pending: state = apply(state, inp)
    return state, pending
