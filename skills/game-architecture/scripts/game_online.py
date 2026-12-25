"""Reference implementations for multiplayer: packet acks, simulated bad networks, rollback,
matchmaking, interest management, bit packing. Plain Python; port the idea, keep the tests."""
import math
from game_systems import Pcg32

# ---------- sequence numbers and acks ----------
def seq_newer(a, b, bits=16):
    """True if sequence number a is newer than b, across wrap-around."""
    half = 1 << (bits - 1)
    return (a > b and a - b <= half) or (a < b and b - a > half)

class AckTracker:
    """Reliability over UDP in the packet header: every packet carries its own sequence number,
    the newest sequence received from the other side, and a 32-bit field acking the 32 before it.
    Each ack therefore arrives up to 33 times; no separate ack packets are needed."""
    def __init__(self): self.local = 0; self.remote = -1; self.received = set(); self.pending = set()
    def header(self):
        seq = self.local & 0xffff; self.local += 1; self.pending.add(seq)
        bits = 0
        for i in range(32):
            if ((self.remote - 1 - i) & 0xffff) in self.received and self.remote >= 0: bits |= 1 << i
        return seq, self.remote & 0xffff, bits
    def on_receive(self, header):
        """Feed a received header. Returns the local sequence numbers it newly acknowledges."""
        seq, ack, bits = header
        self.received.add(seq)
        if self.remote < 0 or seq_newer(seq, self.remote & 0xffff): self.remote = seq
        self.received = {s for s in self.received if ((self.remote - s) & 0xffff) <= 64}
        acked = [s for s in [ack] + [(ack - 1 - i) & 0xffff for i in range(32) if bits >> i & 1] if s in self.pending]
        self.pending.difference_update(acked)
        return acked

class NetSim:
    """Deterministic bad network for tests: latency, jitter, loss, duplication. Reordering follows
    from jitter. Every netcode feature should be tested through something like this."""
    def __init__(self, latency=0.05, jitter=0.02, loss=0.05, duplicate=0.0, seed=1):
        self.latency, self.jitter, self.loss, self.duplicate = latency, jitter, loss, duplicate
        self.rng = Pcg32(seed); self.queue = []; self.n = 0
    def send(self, now, packet):
        for _ in range(2 if self.rng.random() < self.duplicate else 1):
            if self.rng.random() < self.loss: continue
            self.n += 1; self.queue.append((now + self.latency + self.rng.uniform(0, self.jitter), self.n, packet))
    def receive(self, now):
        due = sorted(p for p in self.queue if p[0] <= now); self.queue = [p for p in self.queue if p[0] > now]
        return [p[2] for p in due]

class JitterBuffer:
    """Chooses how far in the past to render remote entities: mean arrival interval plus a multiple
    of its deviation, so a snapshot is almost always there to interpolate to."""
    def __init__(self, interval, smoothing=0.1): self.mean, self.dev, self.k, self.last = interval, 0.0, smoothing, None
    def on_snapshot(self, arrival_time):
        if self.last is not None:
            gap = arrival_time - self.last
            self.dev += self.k * (abs(gap - self.mean) - self.dev); self.mean += self.k * (gap - self.mean)
        self.last = arrival_time
    def delay(self, safety=3.0): return self.mean + safety * self.dev

def rewind_time(server_now, client_rtt, client_interp_delay, max_rewind=0.2):
    """Lag compensation: the time at which the shooter saw the world. Capped so that a slow
    connection cannot hit players who took cover long ago."""
    return server_now - min(client_rtt / 2 + client_interp_delay, max_rewind)

# ---------- rollback ----------
class RollbackSession:
    """Rollback netcode core. step(state, inputs) must be deterministic. Remote inputs are
    predicted by repeating the last known one; when a real input arrives for a past frame and
    differs, the session restores that frame's state and resimulates up to the present."""
    def __init__(self, state, step, players, local, max_rollback=8):
        self.step, self.players, self.local, self.max = step, players, local, max_rollback
        self.frame = 0; self.states = {0: state}; self.inputs = {}; self.confirmed = {}; self.resimulated = 0
    def _input(self, frame, player):
        if (frame, player) in self.confirmed: return self.confirmed[(frame, player)]
        for f in range(frame - 1, max(frame - 60, -1), -1):                     # repeat the last confirmed input
            if (f, player) in self.confirmed: return self.confirmed[(f, player)]
        return 0
    def _simulate(self, frame):
        used = tuple(self._input(frame, p) for p in range(self.players))
        self.inputs[frame] = used; self.states[frame + 1] = self.step(self.states[frame], used)
    def advance(self, local_input):
        self.confirmed[(self.frame, self.local)] = local_input
        self._simulate(self.frame); self.frame += 1
        self.states.pop(self.frame - self.max - 2, None)
    def add_remote_input(self, frame, player, value):
        if frame < self.frame - self.max: raise ValueError('input older than the rollback window: stall or disconnect')
        self.confirmed[(frame, player)] = value
        if frame < self.frame and self.inputs[frame][player] != value:
            for f in range(frame, self.frame): self._simulate(f); self.resimulated += 1
    def state(self): return self.states[self.frame]

def state_checksum(values):
    """Order-dependent checksum of integer state for desync detection: compare between peers every few frames."""
    h = 2166136261
    for v in values: h = ((h ^ (v & 0xffffffff)) * 16777619) & 0xffffffff
    return h

# ---------- matchmaking ----------
def elo_expected(ra, rb): return 1 / (1 + 10 ** ((rb - ra) / 400))
def elo_update(ra, rb, score_a, k=24):
    """score_a: 1 win, 0.5 draw, 0 loss. Returns new (ra, rb). Use Glicko-2 or TrueSkill-like
    systems when uncertainty and teams matter; Elo is the baseline."""
    d = k * (score_a - elo_expected(ra, rb)); return ra + d, rb - d
def search_window(waited, base=50.0, growth=15.0, limit=500.0):
    """Acceptable rating gap grows with waiting time: quality first, then speed."""
    return min(base + growth * waited, limit)
def make_matches(queue, now, size=2):
    """queue: [(player, rating, joined_at)]. Groups rating-adjacent players when the spread fits
    the tightest search window in the group. Returns (matches, still_waiting)."""
    pool = sorted(queue, key=lambda p: p[1]); matches, i = [], 0; waiting = []
    while i < len(pool):
        group = pool[i:i + size]
        if len(group) == size and group[-1][1] - group[0][1] <= min(search_window(now - p[2]) for p in group):
            matches.append([p[0] for p in group]); i += size
        else: waiting.append(pool[i]); i += 1
    return matches, waiting
def balance_teams(players):
    """players: [(name, rating)]. Two teams of equal size with close rating sums: strongest first,
    each to the team that is currently weaker (and not full)."""
    a, b, sa, sb = [], [], 0.0, 0.0; half = (len(players) + 1) // 2
    for name, rating in sorted(players, key=lambda p: -p[1]):
        if (sa <= sb and len(a) < half) or len(b) >= half: a.append(name); sa += rating
        else: b.append(name); sb += rating
    return a, b, abs(sa - sb)

# ---------- relevance ----------
class InterestGrid:
    """Area of interest: entities bucketed in square cells; a client receives entities in cells
    near its player. Add always-relevant sets (team mates, objectives) on top."""
    def __init__(self, cell): self.cell, self.cells, self.where = cell, {}, {}
    def _key(self, x, z): return math.floor(x / self.cell), math.floor(z / self.cell)
    def update(self, entity, x, z):
        key = self._key(x, z); old = self.where.get(entity)
        if old == key: return
        if old is not None: self.cells[old].discard(entity)
        self.cells.setdefault(key, set()).add(entity); self.where[entity] = key
    def remove(self, entity):
        key = self.where.pop(entity, None)
        if key is not None: self.cells[key].discard(entity)
    def relevant(self, x, z, radius_cells=1):
        cx, cz = self._key(x, z); out = set()
        for dx in range(-radius_cells, radius_cells + 1):
            for dz in range(-radius_cells, radius_cells + 1): out |= self.cells.get((cx + dx, cz + dz), set())
        return out
class PriorityAccumulator:
    """When a snapshot cannot hold every entity: each entity gains its priority every tick, the
    highest accumulated ones are sent and reset. Nothing starves; important things go more often."""
    def __init__(self): self.acc = {}
    def select(self, priorities, budget):
        """priorities: {entity: (priority, size)}. Returns entities to send within the byte budget."""
        for e, (p, _) in priorities.items(): self.acc[e] = self.acc.get(e, 0.0) + p
        for e in list(self.acc):
            if e not in priorities: del self.acc[e]
        sent, used = [], 0
        for e in sorted(self.acc, key=lambda k: (-self.acc[k], str(k))):
            size = priorities[e][1]
            if used + size <= budget: sent.append(e); used += size; self.acc[e] = 0.0
        return sent

# ---------- bit packing ----------
class BitWriter:
    def __init__(self): self.value, self.bits = 0, 0
    def write(self, value, bits):
        if not 0 <= value < (1 << bits): raise ValueError('value does not fit')
        self.value |= value << self.bits; self.bits += bits
    def bytes(self): return self.value.to_bytes((self.bits + 7) // 8, 'little')
class BitReader:
    def __init__(self, data): self.value, self.pos, self.size = int.from_bytes(data, 'little'), 0, len(data) * 8
    def read(self, bits):
        if self.pos + bits > self.size: raise ValueError('read past the end of the packet')   # never trust lengths
        v = (self.value >> self.pos) & ((1 << bits) - 1); self.pos += bits; return v
