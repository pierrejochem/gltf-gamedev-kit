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
