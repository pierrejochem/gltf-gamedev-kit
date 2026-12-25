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
