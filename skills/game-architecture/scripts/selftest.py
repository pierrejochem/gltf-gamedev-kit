import math, random
from game_core import *
s = FixedStep(0.1); assert s.advance(0.35)[0] == 2 and s.advance(0.0)[0] == 0
assert FixedStep(0.01).advance(99)[0] == 25
wall = [((5, -10, -10), (5.1, 10, 10))]
p, _ = move_and_slide((0, 0, 0), (.5, .5, .5), (100, 0, 3), wall)
assert p[0] < 4.5 + 1e-6 and abs(p[2]-3) < 1e-6, p       # no tunnelling, slides along the wall
floor = [((-10, -1, -10), (10, 0, 10))]
p, on = move_and_slide((0, 2, 0), (.5, .5, .5), (1, -5, 0), floor)
assert on and abs(p[1]-.5) < 1e-3 and abs(p[0]-1) < 1e-6, p
random.seed(3)
for _ in range(2000):
    pos = [random.uniform(-3, 3) for _ in range(3)]
    if all(-1.5 < c < 1.5 for c in pos): continue
    q, _ = move_and_slide(pos, (.5,)*3, [random.uniform(-6, 6) for _ in range(3)], [((-1,)*3, (1,)*3)])
    assert not all(abs(c) < 1.5-1e-6 for c in q), (pos, q)
g, v = jump_parameters(1.2, 0.4); assert abs(v*0.4-0.5*g*0.16-1.2) < 1e-9
h = SpatialHash(4); pts = [(i, random.uniform(-20, 20), random.uniform(-20, 20)) for i in range(500)]
for q in pts: h.insert(*q)
assert sorted(h.query(1, 2, 7)) == sorted(i for i, x, z in pts if (x-1)**2+(z-2)**2 <= 49)
m = [[0, 0, 0], [1, 1, 0], [0, 0, 0]]
path = astar(m, (0, 0), (0, 2)); assert path[0] == (0, 0) and path[-1] == (0, 2) and (2, 1) in path
assert astar([[0, 1], [1, 0]], (0, 0), (1, 1)) is None
hi = History(); hi.push(0, (0, 0)); hi.push(1, (10, 0)); assert hi.at(.5) == (5, 0)
st, rest = reconcile(10, 2, [(1, 1), (2, 1), (3, 5)], lambda a, b: a+b); assert st == 15 and rest == [(3, 5)]
print("all checks passed")

# ---- game_systems ----
import math, os, tempfile
from game_systems import *
r = Pcg32(42, 54)                                           # reference output of the PCG demo program
assert [r.next_u32() for _ in range(6)] == [0xa15c02b7, 0x7b47f409, 0xba1d3330, 0x83d2f293, 0xbfa4784b, 0xcbed606e]
r = Pcg32(7); counts = [0] * 6
for _ in range(60000): counts[r.below(6)] += 1
assert all(9600 < c < 10400 for c in counts), counts
r = Pcg32(1); assert sum(r.choice('ab', [9, 1]) == 'a' for _ in range(5000)) > 4300
deck = list(range(52)); Pcg32(3).shuffle(deck); d2 = list(range(52)); Pcg32(3).shuffle(d2); assert deck == d2 != list(range(52)) and sorted(deck) == list(range(52))
assert value_noise(3, 4, 9) == hash2(3, 4, 9) and 0 <= fbm(1.3, 2.7) < 1
assert abs(value_noise(2.5, 1.5) - value_noise(2.5001, 1.5)) < 1e-3                     # continuous
assert fbm(10.2, 3.3, seed=1) == fbm(10.2, 3.3, seed=1) != fbm(10.2, 3.3, seed=2)
for seed in range(20):
    g = caves(48, 32, Pcg32(seed)); floor = [(x, y) for y in range(32) for x in range(48) if g[y][x] == 0]
    assert len(floor) > 100 and flood(g, floor[0]) == set(floor), seed                 # one connected cave
    g, rooms = bsp_rooms(64, 40, Pcg32(seed)); assert len(rooms) >= 4
    cells = [(x, y) for y in range(40) for x in range(64) if g[y][x] == 0]
    assert flood(g, cells[0]) == set(cells), seed                                        # every room reachable
    assert all(g[y][x] == 0 for rx, ry, rw, rh in rooms for y in range(ry, ry + rh) for x in range(rx, rx + rw))
    pts = poisson_disk(50, 30, 3.0, Pcg32(seed)); assert len(pts) > 60
    assert min(math.dist(a, b) for i, a in enumerate(pts) for b in pts[:i]) >= 3.0 - 1e-9
sample = ["~~~~~~", "~..~~~", "~.^.~~", "~...~~", "~~~~~~"]                             # sea, sand, hill: hill never touches sea
allowed = adjacency_from_sample(sample)
for seed in range(10):
    out = wave_function_collapse(12, 8, sorted(set(''.join(sample))), allowed, Pcg32(seed)); assert out, seed
    for y in range(8):
        for x in range(12):
            for d, (dx, dy) in enumerate(DIRS):
                if 0 <= x + dx < 12 and 0 <= y + dy < 8: assert out[y + dy][x + dx] in allowed[(out[y][x], d)]
assert wave_function_collapse(3, 1, ['a', 'b'], {('a', 0): {'b'}, ('b', 1): {'a'}}, Pcg32(1), attempts=5) is None

assert can_see((0, 0), (0, 1), (0, 5), 90, 10) and not can_see((0, 0), (0, 1), (0, 11), 90, 10)
assert not can_see((0, 0), (0, 1), (5, 0), 90, 10) and can_see((0, 0), (0, 1), (4, 4.1), 90, 10)
assert not can_see((0, 0), (0, 1), (0, 5), 90, 10, lambda a, b: False)
a = 0.0
for _ in range(31): a = awareness(a, True, 1 / 30)
assert a == 1.0 and abs(awareness(a, False, 1.0) - 0.7) < 1e-12
ctx = {'health': 0.2, 'ammo': 0.9, 'enemy_dist': 4.0}
opts = [('attack', [lambda c: c['ammo'], lambda c: curve_linear(c['health'], 0, 0.5)]),
        ('flee', [lambda c: 1 - c['health'], lambda c: 1 - curve_linear(c['enemy_dist'], 0, 20)]),
        ('reload', [lambda c: 1 - c['ammo']])]
assert utility_choose(opts, ctx)[0] == 'flee' and utility_choose(opts, {**ctx, 'health': 1.0})[0] == 'attack'
assert utility_choose([('x', [lambda c: 0.0])], {}) == (None, 0.0) and abs(curve_logistic(5, 5, 2) - .5) < 1e-12
log = []
def act(name, result): return lambda c: (log.append(name), result)[1]
tree = selector(sequence(act('see', FAILURE), act('shoot', SUCCESS)), sequence(act('hear', SUCCESS), act('search', RUNNING)), act('patrol', SUCCESS))
assert tree({}) == RUNNING and log == ['see', 'hear', 'search']
actions = [('get_axe', {'has_axe': False}, {'has_axe': True}, 2), ('chop', {'has_axe': True}, {'has_wood': True}, 4),
           ('gather', {}, {'has_wood': True}, 8), ('fire', {'has_wood': True}, {'warm': True}, 1)]
assert goap_plan({'has_axe': False}, {'warm': True}, actions) == ['get_axe', 'chop', 'fire']
assert goap_plan({'has_axe': False}, {'warm': True}, [a for a in actions if a[0] != 'chop']) == ['gather', 'fire']
assert goap_plan({}, {'rich': True}, actions) is None
pos, vel = [0.0, 0.0], [0.0, 0.0]
for _ in range(1200):
    ax, az = arrive(pos, vel, (10, 5), 4, 12, 3); vel = [vel[0] + ax / 60, vel[1] + az / 60]; pos = [pos[0] + vel[0] / 60, pos[1] + vel[1] / 60]
    assert math.hypot(*vel) <= 4 + 1e-6
assert math.dist(pos, (10, 5)) < 0.05 and math.hypot(*vel) < 0.05
assert math.hypot(*seek((0, 0), (0, 0), (5, 0), 4, 12)) == 4 and separation((0, 0), [(1, 0), (9, 9)], 2) == (-0.5, 0.0)
t = intercept_time((0, 0, 0), (10, 0, 0), (0, 5, 0), 20); hit = (10, 5 * t, 0); assert abs(math.dist((0, 0, 0), hit) - 20 * t) < 1e-9
assert intercept_time((0, 0, 0), (10, 0, 0), (30, 0, 0), 20) is None
lo, hi = launch_angles(20, 30, 2)
for ang in (lo, hi):
    tt = 30 / (20 * math.cos(ang)); assert abs(20 * math.sin(ang) * tt - .5 * 9.81 * tt * tt - 2) < 1e-9
assert launch_angles(5, 30, 2) is None
wall = lambda a, b: (a[0] < 5) != (b[0] < 5)
assert cover_score((6, 0), (8, 0), (0, 0), wall) > cover_score((16, 0), (8, 0), (0, 0), wall) > cover_score((3, 0), (8, 0), (0, 0), wall) == 0

assert radial_deadzone(.1, .1) == (0, 0) and abs(math.hypot(*radial_deadzone(.7, .7)) - 1) < 1e-12
x, y = radial_deadzone(.3, .4); assert abs(y / x - 4 / 3) < 1e-12 and abs(math.hypot(x, y) - .4) < 1e-12   # direction kept
assert response_curve(-.5) == -.25
a = 0.0
for _ in range(120): a = smooth_exp(a, 1, 5, 1 / 120)
assert abs(a - smooth_exp(0, 1, 5, 1.0)) < 1e-12
x, v, peak = 0.0, 0.0, 0.0
for _ in range(300): x, v = spring_damped(x, v, 1, 2, 1, 1 / 60); peak = max(peak, x)
assert abs(x - 1) < 1e-3 and peak <= 1 + 1e-9
x, v, peak = 0.0, 0.0, 0.0
for _ in range(300): x, v = spring_damped(x, v, 1, 2, 0.3, 1 / 60); peak = max(peak, x)
assert peak > 1.1 and abs(x - 1) < 1e-2
x, v = 0.0, 0.0
for _ in range(50): x, v = spring_damped(x, v, 1, 30, 0.1, 0.5); assert abs(x) < 10                     # huge steps stay stable
assert abs(hfov_to_vfov(90, 16 / 9) - 58.7155) < 1e-3 and abs(vfov_to_hfov(hfov_to_vfov(103, 16 / 9), 16 / 9) - 103) < 1e-9
assert abs(cm_per_360(800, 0.022 * 2) - 25.98) < 0.01 and abs(zoom_sensitivity(1, 90, 90) - 1) < 1e-12 and zoom_sensitivity(1, 90, 30) < .3
assert camera_arm((0, 1.6, 0), (0, 0, 1), 4, None)[1] == 4 and camera_arm((0, 1.6, 0), (0, 0, 1), 4, 1.5)[0] == (0, 1.6, 1.3)
assert camera_arm((0, 0, 0), (0, 0, 1), 4, 0.1)[1] == 0.3
b = InputBuffer(0.1); b.press('jump', 1.0); assert b.consume('jump', 1.08) and not b.consume('jump', 1.09)
b.press('jump', 2.0); assert not b.consume('jump', 2.2)

def rename_health(d): d['hp'] = d.pop('health'); return d
m = {0: rename_health, 1: lambda d: {**d, 'items': []}}
assert migrate({'health': 5}, m, 2) == {'hp': 5, 'items': [], 'version': 2} and migrate({'version': 2, 'hp': 1}, m, 2)['hp'] == 1
try: migrate({'version': 3}, m, 2); raise SystemExit('newer save accepted')
except ValueError: pass
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, 'slot1.sav'); assert load_checked(p) == (None, 'none')
    save_atomic(p, {'version': 2, 'hp': 5}); save_atomic(p, {'version': 2, 'hp': 9})
    assert load_checked(p) == ({'version': 2, 'hp': 9}, 'main')
    with open(p, 'r+b') as f: f.seek(12); f.write(b'XX')                                 # damage the main file
    assert load_checked(p) == ({'version': 2, 'hp': 5}, 'backup')
    with open(p, 'wb') as f: f.write(b'')
    assert load_checked(p)[1] == 'backup' and not os.path.exists(p + '.tmp')

q = quantize(12.34, -512, 512, 16); assert abs(dequantize(q, -512, 512, 16) - 12.34) <= 1024 / 65535 / 2 + 1e-12
assert quantize(9999, -512, 512, 16) == 65535 and quantize(-9999, -512, 512, 16) == 0
random.seed(5)
for _ in range(2000):
    qq = [random.gauss(0, 1) for _ in range(4)]; l = math.sqrt(sum(c * c for c in qq)); qq = [c / l for c in qq]
    out = quat_unpack(*quat_pack(qq)); dotp = abs(sum(a * b for a, b in zip(qq, out)))
    assert dotp > 1 - 2e-6, dotp                                                           # same rotation (q and -q are equal)
mask, vals = delta_encode([1, 2, 3, 4], [1, 9, 3, 7]); assert (mask, vals) == (0b1010, [9, 7]) and delta_decode([1, 2, 3, 4], mask, vals) == [1, 9, 3, 7]
off, rtt = clock_offset(10.0, 110.05, 110.06, 10.11); assert abs(off - 100) < 1e-9 and abs(rtt - 0.1) < 1e-9
assert abs(interpolation_delay(0.05, 0.01) - 0.12) < 1e-12 and bandwidth_kbps(20, 100, 20) == (2000 + 320) * 20 / 1000
tb = TokenBucket(2, 3); assert [tb.allow(0) for _ in range(4)] == [True, True, True, False] and tb.allow(0.5) and not tb.allow(0.5)
print("systems checks passed")

# ---- game_online ----
from game_online import *
assert seq_newer(1, 0) and seq_newer(0, 65535) and not seq_newer(65535, 0) and not seq_newer(5, 5)
a, b = AckTracker(), AckTracker(); link_ab, link_ba = NetSim(0.05, 0.03, 0.25, 0.05, seed=3), NetSim(0.05, 0.03, 0.25, 0.05, seed=4)
sent_a, acked_a, got_b, t = [], set(), set(), 0.0
for tick in range(400):
    t = tick / 60
    if tick < 300: h = a.header(); sent_a.append(h[0]); link_ab.send(t, h)
    else: link_ab.send(t, a.header())                         # keep talking so late acks can flow
    link_ba.send(t, b.header())
    for h in link_ab.receive(t): got_b.add(h[0]); b.on_receive(h)
    for h in link_ba.receive(t): acked_a.update(a.on_receive(h))
first = set(sent_a[:300])
assert acked_a & first <= got_b and len(got_b & first) > 180                  # never acks a packet that was lost
assert len(acked_a & first) >= len(got_b & first) - 2, (len(acked_a & first), len(got_b & first))   # and misses almost none
w = AckTracker(); w.local = 65530; r = AckTracker()
for _ in range(12): hdr = w.header(); r.on_receive(hdr)
assert r.remote == 5 and set(w.on_receive(r.header())) == {(65530 + i) & 0xffff for i in range(12)}   # wrap-around
sim = NetSim(0.1, 0.0, 0.0); sim.send(0, 'x'); assert sim.receive(0.05) == [] and sim.receive(0.1) == ['x']
jb = JitterBuffer(0.05); rj = Pcg32(9); tt = 0.0
for _ in range(300): tt += 0.05 + rj.uniform(-0.01, 0.01); jb.on_snapshot(tt)
assert 0.05 < jb.delay() < 0.09
steady = JitterBuffer(0.05)
for i in range(100): steady.on_snapshot(i * 0.05)
assert abs(steady.delay() - 0.05) < 1e-6 and rewind_time(10, 0.08, 0.1) == 10 - 0.14 and rewind_time(10, 0.6, 0.1) == 9.8

# prediction + reconciliation through a lossy link ends in agreement with the server
def run_prediction(loss):
    up, down = NetSim(0.04, 0.02, loss, seed=11), NetSim(0.04, 0.02, loss, seed=12)
    server_pos, server_seq, client_pos, pending, worst = 0, 0, 0, [], 0
    for tick in range(600):
        now = tick / 60
        if tick < 480:
            move = (1, 1, -1, 2)[tick // 20 % 4]; seq = tick + 1
            pending.append((seq, move)); client_pos += move
            up.send(now, list(pending[-8:]))                                   # resend recent inputs: loss costs nothing
        else: up.send(now, list(pending[-8:]))
        for packet in up.receive(now):
            for seq, move in packet:
                if seq > server_seq: server_pos += move; server_seq = seq     # an input lost for good is skipped, never waited for
        down.send(now, (server_seq, server_pos))
        for seq, pos in down.receive(now):
            client_pos, pending = reconcile(pos, seq, pending, lambda s, m: s + m)
        worst = max(worst, len(pending))
    return server_pos, client_pos, server_seq, worst
sp, cp, sseq, worst = run_prediction(0.0); assert sp == cp and sseq == 480 and worst < 20
sp, cp, sseq, worst = run_prediction(0.2); assert sp == cp and sseq == 480, (sp, cp, sseq)

def step(state, inputs): return (state[0] + inputs[0] * 3 + inputs[1], (state[1] * 31 + inputs[0] - inputs[1] * 7) % 100003)
script = [[(f * 7 + p * 3) // 5 % 3 - 1 for p in range(2)] for f in range(200)]
truth = (0, 1)
for f in range(200): truth = step(truth, tuple(script[f]))
for delay in (0, 3, 7):
    s0, s1 = RollbackSession((0, 1), step, 2, 0), RollbackSession((0, 1), step, 2, 1)
    for f in range(200):
        s0.advance(script[f][0]); s1.advance(script[f][1])
        g = f - delay
        if g >= 0: s0.add_remote_input(g, 1, script[g][1]); s1.add_remote_input(g, 0, script[g][0])
    for g in range(200 - delay, 200): s0.add_remote_input(g, 1, script[g][1]); s1.add_remote_input(g, 0, script[g][0])
    assert s0.state() == s1.state() == truth, delay
    assert s0.resimulated > 0 and s0.resimulated <= 200 * (delay + 1)             # mispredictions were corrected, within the window
try: s0.add_remote_input(100, 1, 1); raise SystemExit('accepted an input outside the rollback window')
except ValueError: pass
assert state_checksum([1, 2, 3]) != state_checksum([3, 2, 1]) and state_checksum([-1]) == state_checksum([0xffffffff])

assert abs(elo_expected(1500, 1500) - .5) < 1e-12 and abs(elo_expected(1900, 1500) - 10 / 11) < 1e-9
ra, rb = elo_update(1500, 1500, 1); assert (ra, rb) == (1512, 1488) and abs(sum(elo_update(1700, 1400, 0)) - 3100) < 1e-9
assert search_window(0) == 50 and search_window(10) == 200 and search_window(999) == 500
q = [('a', 1500, 0), ('b', 1530, 0), ('c', 1900, 0), ('d', 2100, 0), ('e', 1000, 0)]
m, waiting = make_matches(q, 1); assert m == [['a', 'b']] and len(waiting) == 3
m, waiting = make_matches(q, 20); assert ['c', 'd'] in m and [p[0] for p in waiting] == ['e']
ta, tb, diff = balance_teams([('p%d' % i, r) for i, r in enumerate([2000, 1800, 1700, 1500, 1400, 1200])])
assert len(ta) == len(tb) == 3 and diff <= 200
g = InterestGrid(10); g.update('a', 5, 5); g.update('b', 14, 5); g.update('c', 95, 95); g.update('a', 6, 6)
assert g.relevant(5, 5) == {'a', 'b'} and g.relevant(5, 5, 0) == {'a'}
g.update('c', 12, 12); g.remove('b'); assert g.relevant(5, 5) == {'a', 'c'}
pa = PriorityAccumulator(); pr = {'player': (10, 40), 'door': (1, 40), 'crate': (1, 40)}; counts = {k: 0 for k in pr}
for _ in range(100):
    for e in pa.select(pr, 40): counts[e] += 1
assert counts['player'] > 70 and counts['door'] >= 5 and counts['crate'] >= 5 and sum(counts.values()) == 100
bw = BitWriter(); bw.write(5, 3); bw.write(1023, 10); bw.write(0, 1); bw.write(77777, 17)
br = BitReader(bw.bytes()); assert [br.read(3), br.read(10), br.read(1), br.read(17)] == [5, 1023, 0, 77777] and len(bw.bytes()) == 4
for bad in (lambda: bw.write(8, 3), lambda: br.read(9)):
    try: bad(); raise SystemExit('bit packing accepted bad input')
    except ValueError: pass

# ---- game_bots ----
from game_bots import *
def aim_run(skill_name, seed):
    rng = Pcg32(seed); aim = AimModel(SKILLS[skill_name], rng); t = 0.0; first_move = on_at = None; errs = []
    for i in range(240):
        dy, dp = aim.update('enemy', 60.0, 10.0, 0.0, 1 / 60); t += 1 / 60
        assert math.hypot(dy, dp) <= SKILLS[skill_name]['turn_rate'] / 60 + 1e-9
        if first_move is None and (dy or dp): first_move = t
        if on_at is None and aim.ready_to_fire(60.0, 10.0, 6.0): on_at = t
        if t > 2.5: errs.append(aim.off_target(60.0, 10.0))
    return first_move, on_at, sum(errs) / len(errs)
stats = {k: [aim_run(k, s) for s in range(20)] for k in SKILLS}
for k in SKILLS:
    assert all(abs(r[0] - SKILLS[k]['reaction']) < 0.03 for r in stats[k]), k                  # waits its reaction time
    assert all(r[2] <= SKILLS[k]['aim_error'] * 1.05 + 0.2 for r in stats[k]), k               # settles within its error
avg = lambda k, i: sum(r[i] for r in stats[k] if r[i] is not None) / 20
assert avg('hard', 1) < avg('normal', 1) < avg('easy', 1) and avg('hard', 2) < avg('normal', 2) < avg('easy', 2)
aim = AimModel(SKILLS['hard'], Pcg32(1)); aim.update('a', 30, 0, 0, 0.5); assert aim.update('b', 30, 0, 0, 0.01) == (0.0, 0.0)   # new target: reacts again
aim = AimModel(SKILLS['hard'], Pcg32(1), yaw=170)
for _ in range(120): aim.update('a', -170, 0, 0, 1 / 60)
assert aim.off_target(-170, 0) < 2.5 and abs(aim.yaw) > 165                                   # turns the short way across 180
s = lerp_skill(0.5); assert SKILLS['hard']['reaction'] < s['reaction'] < SKILLS['easy']['reaction']
bf = BurstFire(SKILLS['easy']); shots = [bf.update(True, 0.05) for _ in range(40)]
assert sum(shots) < 20 and shots[0] and any(not x for x in shots[6:14]) and not bf.update(False, 1)
pf = PathFollower([(0, 0), (4, 0), (4, 4)]); pos = (0.0, 0.0); result = None
for _ in range(400):
    result, d = pf.update(pos, 1 / 60)
    if result != 'move': break
    pos = (pos[0] + d[0] * 3 / 60, pos[1] + d[1] * 3 / 60)
assert result == 'arrived' and math.dist(pos, (4, 4)) <= 0.5
pf = PathFollower([(9, 0)]); results = [pf.update((1.0, 0.0), 0.1)[0] for _ in range(12)]
assert results[:9] == ['move'] * 9 and 'stuck' in results
tm = TargetMemory(4.0); tm.see('e1', (1, 2), 10.0); bel = tm.believed(12.0)
assert bel['e1'] == ((1, 2), 0.5) and tm.believed(14.5) == {}
base = {'health': 1.0, 'ammo': 1.0, 'threat': 0.0, 'objective_urgency': 0.5, 'last_seen_confidence': 0.0}
assert choose_goal(base) == 'objective' and choose_goal({**base, 'threat': 0.9}) == 'engage'
assert choose_goal({**base, 'threat': 0.9, 'health': 0.1}) == 'retreat' and choose_goal({**base, 'ammo': 0.05}) == 'resupply'
assert choose_goal({**base, 'last_seen_confidence': 0.95, 'objective_urgency': 0.0}) == 'hunt'
c = bot_command((0, 1), 0, (1, 0)); assert abs(c['move'][0]) < 1e-12 and abs(c['move'][1] - 1) < 1e-12        # facing +z, moving +z = forward
c = bot_command((1, 0), 0, (0, 0)); assert abs(c['move'][0] - 1) < 1e-12 and abs(c['move'][1]) < 1e-12
c = bot_command((1, 0), 90, (0, 0)); assert abs(c['move'][1] - 1) < 1e-12 and bot_command(None, 0, (0, 0))['move'] == (0.0, 0.0)

# ---- level_tools ----
from level_tools import *
arena = ["###############",
         "#A....#.......#",
         "#.....#.......#",
         "#.....#...##..#",
         "#.............#",
         "#..##.....#...#",
         "#.........#..B#",
         "###############"]
A, B = (1, 1), (13, 6)
assert line_of_sight(arena, (1, 1), (5, 1)) and not line_of_sight(arena, (1, 1), (8, 1)) and not line_of_sight(arena, A, B)
assert line_of_sight(arena, (1, 4), (13, 4)) and longest_sightline(arena)[0] >= 12
exp = exposure_map(arena); assert exp[(7, 4)] > exp[(1, 1)] and all(0 <= v <= 1 for v in exp.values())
f = distance_field(arena, [A]); assert f[A] == 0 and abs(f[(5, 1)] - 4) < 1e-9 and f[B] > math.dist(A, B)
p = shortest_path(arena, A, B); assert p[0] == A and p[-1] == B and all(not solid(arena, x, y) for x, y in p)
assert abs(sum(math.dist(p[i], p[i + 1]) for i in range(len(p) - 1)) - f[B]) < 1e-9
assert abs(time_to_contact(arena, A, B, 2.0, 5.0) - f[B] * 2 / 5 / 2) < 1e-9
ta, tb, diff = objective_balance(arena, [A], [B], (7, 4), 2.0, 5.0); assert diff < 1.0, (ta, tb)
sealed = ["#####", "#.#.#", "#####"]; assert travel_time(sealed, (1, 1), (3, 1)) is None and shortest_path(sealed, (1, 1), (3, 1)) is None
door = ["#########", "#...#...#", "#.......#", "#...#...#", "#########"]
ch = chokepoints(door, (1, 1), (7, 1)); assert (4, 2) in ch and not alternative_routes(door, (1, 2), (7, 2), (4, 2))
two = ["#########", "#.......#", "#...#...#", "#.......#", "#########"]; assert alternative_routes(two, (1, 2), (7, 2), (4, 1))
cl = clearance_map(arena); assert cl[(1, 1)] == 1 and cl[(3, 3)] == 2 and 0.3 < cover_ratio(arena) < 0.9
spawns = [(1, 1), (1, 6), (13, 1), (13, 6), (7, 4)]
assert pick_spawn(arena, spawns, [(12, 6)]) == (1, 1) and pick_spawn(arena, spawns, [(2, 2)]) == (13, 1) and pick_spawn(arena, spawns, []) == (1, 1)
assert pick_spawn(arena, [(7, 4), (8, 4)], [(6, 4)]) == (8, 4)                              # nothing safe: farthest
hm = Heatmap(1.0)
for x, y in [(7.2, 4.1), (7.8, 4.9), (7.5, 4.5), (2.5, 2.5)]: hm.add(x, y)
assert hm.hotspots(1) == [((7, 4), 3.0)] and hm.normalized()[(2, 2)] == 1 / 3 and (1, 1) in hm.unused(arena)
from simulate import duel, matchmaking
wins = lambda x, y: sum(duel(x, y, s) == 'a' for s in range(60)) / 60
assert wins('hard', 'normal') > 0.8 and wins('normal', 'easy') > 0.8 and 0.3 < wins('normal', 'normal') < 0.7   # levels are ordered, mirror is even
busy, quiet = matchmaking(60, minutes=20), matchmaking(4, minutes=20)
assert busy[0] < quiet[0] and busy[2] < quiet[2]                                      # more players: shorter waits, closer matches
print("online, bots and level checks passed")

# buildings: floating parts, holes and gaps in a GLB
import os, struct, sys, tempfile
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'gltf-format', 'scripts'))
import glbtool
from building_check import box_mesh, check_glb, wall_boxes

def glb(parts):
    """parts: [(name, (positions, triangles), translation)] -> path of a GLB"""
    doc = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": []}], "nodes": [], "meshes": [],
           "accessors": [], "bufferViews": []}
    blob = bytearray()
    for name, (pos, tris), at in parts:
        flat = [i for t in tris for i in t]
        for data, fmt, ctype, kind, count in ((sum(map(list, pos), []), "f", 5126, "VEC3", len(pos)),
                                              (flat, "I", 5125, "SCALAR", len(flat))):
            doc["bufferViews"].append({"buffer": 0, "byteOffset": len(blob), "byteLength": 4 * len(data)})
            blob += struct.pack("<%d%s" % (len(data), fmt), *data)
            doc["accessors"].append({"bufferView": len(doc["bufferViews"]) - 1, "componentType": ctype,
                                     "type": kind, "count": count})
        n = len(doc["meshes"]); a = len(doc["accessors"])
        doc["meshes"].append({"primitives": [{"attributes": {"POSITION": a - 2}, "indices": a - 1}]})
        doc["nodes"].append({"name": name, "mesh": n, "translation": list(at)})
        doc["scenes"][0]["nodes"].append(n)
    doc["buffers"] = [{"byteLength": len(blob)}]
    path = os.path.join(tempfile.mkdtemp(), "b.glb")
    glbtool.write_glb(path, doc, bytes(blob))
    return path

def found(parts, **kw):
    return sorted((f["kind"], f["name"]) for f in check_glb(glb(parts), **kw)["findings"])

def box(name, size, at):
    return (name, box_mesh((0, 0, 0), size), at)

floor = box("floor", (4, .2, 4), (0, -.2, 0))
wall = box("wall_a", (4, 3, .2), (0, 0, 0))
assert found([floor, wall]) == []
assert found([floor, wall, box("lamp", (.2, .2, .2), (2, 2, 2))]) == [("floating", "lamp")]
assert found([floor, box("cup", (.1, .1, .1), (1, .03, 1))]) == [("floating", "cup")]      # 3 cm above the floor
assert found([floor, box("crate", (1, 1, 1), (1, 0, 1)), box("cup", (.1, .1, .1), (1.4, 1, 1.4))]) == []  # stacked
assert found([floor, box("post", (.1, 1, .1), (1, -.1, 1))]) == []                          # sunk into the floor
assert found([floor, wall, box("picture", (1, 1, .05), (1, 1, .2))]) == []                  # fixed to the wall
assert found([box("a", (1, 1, 1), (0, 2, 0)), box("b", (1, 1, 1), (0, 3, 0))]) == [("floating", "a"), ("floating", "b")]
pos, tris = box_mesh((0, 0, 0), (4, 3, .2))
assert found([floor, ("wall_a", (pos, tris[2:]), (0, 0, 0))]) == [("hole", "wall_a")]       # a face is missing
assert found([floor, ("window_glass", (pos, tris[2:]), (0, 0, 0))]) == []                   # open on purpose
assert found([floor, wall, box("wall_b", (.2, 3, 2), (0, 0, .22))]) == [("gap", "wall_a")]  # 2 cm slit in a corner
assert found([floor, wall, box("wall_b", (.2, 3, 2), (0, 0, .2))]) == []

# walls with openings are closed by construction
door, window = (1, 0, 1, 2.1), (3, 1, 1.2, 1)                                              # x, sill, width, height
segments = wall_boxes(6, 3, .2, [door, window])
parts = [floor, box("slab", (2, .2, 4), (4, -.2, 0))] + [box("wall_%d" % i, s, at) for i, (at, s) in enumerate(segments)]
assert found(parts) == []
area = sum(s[0] * s[1] for _, s in segments)
assert abs(area - (18 - 1 * 2.1 - 1.2 * 1)) < 1e-9, area
for bad in ([(5.5, 0, 1, 2)], [(1, 0, 1, 2), (1.5, 0, 1, 2)]):                             # outside, overlapping
    try:
        wall_boxes(6, 3, .2, bad); raise AssertionError("accepted %r" % bad)
    except ValueError:
        pass
print("buildings: ok")
