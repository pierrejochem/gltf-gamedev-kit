import math, random
from ui_audio import *
assert abs(db_to_linear(-6.0206) - .5) < 1e-5 and abs(linear_to_db(.1) + 20) < 1e-12 and linear_to_db(0) == -math.inf
assert slider_to_gain(0) == 0 and slider_to_gain(1) == 1 and abs(slider_to_gain(.5) - db_to_linear(-20)) < 1e-12
assert abs(semitones_to_ratio(12) - 2) < 1e-12 and abs(semitones_to_ratio(7) - 1.4983) < 1e-4
for i in range(11):
    a, b = equal_power(i / 10); assert abs(a * a + b * b - 1) < 1e-12
assert pan_gains(-1)[1] < 1e-12 and abs(pan_gains(0)[0] - math.sqrt(.5)) < 1e-12
assert distance_gain('inverse', .5) == 1 and abs(distance_gain('inverse', 3) - 1 / 3) < 1e-12
assert distance_gain('linear', 5, ref=1, max_dist=9) == .5 and distance_gain('linear', 99, max_dist=9) == 0
assert distance_gain('exponential', 4, rolloff=2) == 1 / 16
for m in ('inverse', 'linear', 'exponential'):
    g = [distance_gain(m, d, max_dist=50) for d in range(0, 60)]; assert all(x >= y for x, y in zip(g, g[1:])) and g[0] == 1
assert doppler_ratio(0, 0) == 1 and doppler_ratio(0, 34.3) > 1.1 and doppler_ratio(0, -34.3) < 0.92
g = 1.0
for _ in range(600): g = duck(g, True, 1 / 60)
assert abs(g - db_to_linear(-9)) < 1e-6
for _ in range(600): g = duck(g, False, 1 / 60)
assert abs(g - 1) < 1e-6
a = 0.0
for _ in range(10): a = one_pole(a, 1, 0.1, 0.01)
b = one_pole(0.0, 1, 0.1, 0.1); assert abs(a - b) < 1e-12 and abs(b - (1 - math.exp(-1))) < 1e-12   # frame-rate independent
assert occlusion_cutoff(0) == 20000 and abs(occlusion_cutoff(1) - 800) < 1e-9 and abs(occlusion_cutoff(.5) - 4000) < 1e-9
v = [(1, 5, .9), (2, 1, .5), (3, 1, .2)]
assert pick_voice(v[:2], 3, 0, 0) == ('play', None) and pick_voice(v, 3, 1, .3) == ('steal', 3)
assert pick_voice(v, 3, 1, .1) == ('drop', None) and pick_voice(v, 3, 9, 0)[1] == 3
rng = random.Random(4); last = -1
for _ in range(300):
    c, pitch, gain = variation(0, rng, 4, last); assert c != last and 0 <= c < 4 and .97 < pitch < 1.03 and .84 < gain <= 1; last = c
assert beat_time(0, 120, 4, 0.1) == 2.0 and beat_time(0, 120, 4, 2.0) == 2.0 and beat_time(1, 120, 4, 2.2, 'beat') == 2.5
assert ui_scale(1280, 720) == 1280 / 1920 and ui_scale(2560, 1080) == 1 and ui_scale(2560, 1080, mode='fill') == 2560 / 1920
r = safe_rect(1000, 500, (40, 0, 40, 20), 0.05); assert r == (65, 25, 870, 430)
assert anchor(r, 1, 1, 100, 50) == (835, 405) and anchor(r, 0, 0, 100, 50, (8, 8)) == (73, 33) and anchor((0, 0, 200, 100), .5, .5, 100, 50) == (50, 25)
assert abs(contrast_ratio((0, 0, 0), (1, 1, 1)) - 21) < 1e-9 and contrast_ratio((1, 1, 1), (1, 1, 1)) == 1
assert abs(contrast_ratio((0x76 / 255,) * 3, (1, 1, 1)) - 4.54) < 0.01                 # #767676 on white: the AA boundary grey
assert marker_position((0, 0, .5, 1), 800, 600) == (400, 300, True, 0.0)
assert marker_position((.5, .5, .5, 1), 800, 600)[:3] == (600, 150, True)
x, y, on, ang = marker_position((3, 0, .5, 1), 800, 600); assert (x, y, on) == (760, 300, False) and ang == 0
x, y, on, ang = marker_position((0, 5, .5, 1), 800, 600); assert (x, y, on) == (400, 40, False) and abs(ang + math.pi / 2) < 1e-12
x, y, on, ang = marker_position((.2, 0, .5, -1), 800, 600); assert on is False and x == 760 and y == 300       # behind and to the right (view x > 0)
x, y, on, ang = marker_position((0, 0, .5, -1), 800, 600); assert (x, y, on) == (400, 560, False)
for _ in range(2000):
    c = [random.uniform(-9, 9) for _ in range(3)] + [random.choice((-1, 1)) * random.uniform(.01, 5)]
    x, y, on, _ = marker_position(c, 800, 600); assert -1e-6 <= x <= 800 + 1e-6 and -1e-6 <= y <= 600 + 1e-6
    if not on: assert abs(x - 40) < 1e-6 or abs(x - 760) < 1e-6 or abs(y - 40) < 1e-6 or abs(y - 560) < 1e-6
rects = {'play': (100, 100, 200, 50), 'options': (100, 170, 200, 50), 'quit': (100, 240, 200, 50), 'news': (400, 100, 200, 190)}
assert focus_neighbour(rects, 'play', (0, 1)) == 'options' and focus_neighbour(rects, 'quit', (0, -1)) == 'options'
assert focus_neighbour(rects, 'options', (1, 0)) == 'news' and focus_neighbour(rects, 'play', (0, -1)) is None
assert text_fits(10, 8, 120) and not text_fits(10, 8, 100) and format_time(125.9) == '2:05' and format_time(-3) == '0:00'
print("all checks passed")
