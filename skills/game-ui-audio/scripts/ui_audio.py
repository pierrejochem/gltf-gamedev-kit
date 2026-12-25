"""Reference UI and audio math in plain Python: port to any engine. Run selftest.py after changes."""
import math

# ---------- audio ----------
def db_to_linear(db): return 10 ** (db / 20)
def linear_to_db(gain): return 20 * math.log10(gain) if gain > 0 else -math.inf
def slider_to_gain(t, floor_db=-40.0):
    """Volume slider 0..1 -> gain. Loudness is heard logarithmically, so map the slider to decibels."""
    return 0.0 if t <= 0 else db_to_linear(floor_db * (1 - min(t, 1.0)))
def semitones_to_ratio(n): return 2 ** (n / 12)                                # playback-rate factor
def equal_power(t):
    """Crossfade or pan gains (a, b) with a*a + b*b = 1, so loudness stays level through the middle."""
    t = max(0.0, min(1.0, t)); return math.cos(t * math.pi / 2), math.sin(t * math.pi / 2)
def pan_gains(pan): return equal_power((pan + 1) / 2)                           # pan -1 (left) .. 1 (right)

def distance_gain(model, d, ref=1.0, max_dist=10000.0, rolloff=1.0):
    """The three distance models of the Web Audio API (also OpenAL's clamped models)."""
    if model == 'inverse':
        return ref / (ref + rolloff * (max(d, ref) - ref))
    if model == 'linear':
        d = max(ref, min(d, max_dist)); return 1 - min(rolloff, 1.0) * (d - ref) / (max_dist - ref)
    if model == 'exponential':
        return (max(d, ref) / ref) ** -rolloff
    raise ValueError(model)
def doppler_ratio(v_listener_towards, v_source_towards, c=343.0):
    """Pitch factor; speeds are along the line between the two, positive when approaching."""
    return (c + v_listener_towards) / max(c - v_source_towards, 1e-3)
def one_pole(current, target, time_constant, dt):
    """Smooth a gain or filter change (duck, fade) without clicks; ~63% of the way after time_constant."""
    return target + (current - target) * math.exp(-dt / max(time_constant, 1e-6))
def duck(music_gain, voice_active, dt, depth_db=-9.0, attack=0.05, release=0.4):
    target = db_to_linear(depth_db) if voice_active else 1.0
    return one_pole(music_gain, target, attack if voice_active else release, dt)
def occlusion_cutoff(blocked, open_hz=20000.0, blocked_hz=800.0):
    """Low-pass cutoff for a sound behind geometry; blocked 0..1. Interpolated on a log scale."""
    return open_hz * (blocked_hz / open_hz) ** max(0.0, min(1.0, blocked))

def pick_voice(voices, max_voices, new_priority, new_audible):
    """Voice limiting. voices: list of (id, priority, audible_gain). Returns ('play', None),
    ('steal', id) or ('drop', None). Steals the quietest voice of the lowest priority."""
    if len(voices) < max_voices: return 'play', None
    victim = min(voices, key=lambda v: (v[1], v[2]))
    if (victim[1], victim[2]) < (new_priority, new_audible): return 'steal', victim[0]
    return 'drop', None
def variation(index, rng, samples, last=-1, pitch_cents=50, gain_db=1.5):
    """Pick a sample that is not the previous one, plus small random pitch and gain offsets."""
    choice = rng.randrange(samples - 1) if samples > 1 else 0
    if samples > 1 and choice >= last >= 0: choice += 1
    return choice, semitones_to_ratio(rng.uniform(-pitch_cents, pitch_cents) / 100), db_to_linear(rng.uniform(-gain_db, 0))
def beat_time(start, bpm, beats_per_bar, now, quantize='bar'):
    """Next bar or beat boundary at or after `now`: when to switch adaptive music sections."""
    step = 60 / bpm * (beats_per_bar if quantize == 'bar' else 1)
    return start + math.ceil(max(now - start, 0) / step - 1e-9) * step

# ---------- UI ----------
def ui_scale(width, height, design_w=1920, design_h=1080, mode='fit'):
    """Scale factor for a UI designed at design_w x design_h. fit = whole design visible."""
    sx, sy = width / design_w, height / design_h
    return {'fit': min(sx, sy), 'fill': max(sx, sy), 'width': sx, 'height': sy}[mode]
def safe_rect(width, height, insets=(0, 0, 0, 0), margin=0.0):
    """(x, y, w, h) inside device insets (left, top, right, bottom) plus a margin fraction of the short side."""
    m = margin * min(width, height); l, t, r, b = insets
    return l + m, t + m, width - l - r - 2 * m, height - t - b - 2 * m
def anchor(rect, ax, ay, w, h, offset=(0, 0)):
    """Top-left of a w x h widget anchored at fraction (ax, ay) of rect, e.g. (1, 1) = bottom right."""
    x, y, rw, rh = rect
    return x + (rw - w) * ax + offset[0], y + (rh - h) * ay + offset[1]

def relative_luminance(rgb):
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]   # sRGB 0..1 in
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
def contrast_ratio(a, b):
    """WCAG 2 contrast ratio, 1..21. Text needs 4.5 (3 for large text) at level AA."""
    la, lb = sorted((relative_luminance(a), relative_luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)

def marker_position(clip, width, height, margin=40.0):
    """Screen position for a world marker from its clip-space position (x, y, z, w) = projection*view*world.
    Returns (x, y, on_screen, angle). Off-screen or behind markers are clamped to the screen edge;
    angle (radians, 0 = right, clockwise with y down) points an arrow towards the target."""
    x, y, _, w = clip
    if abs(w) < 1e-6: w = 1e-6
    nx, ny = x / w, y / w
    if w < 0: nx, ny = -nx, -ny                    # behind the camera: the projection is mirrored
    on = w > 0 and abs(nx) <= 1 and abs(ny) <= 1
    cx, cy = width / 2, height / 2
    if on: return cx + nx * cx, cy - ny * cy, True, 0.0
    dx, dy = nx * cx, -ny * cy
    if w < 0 and abs(dx) < 1e-6 and abs(dy) < 1e-6: dy = 1.0     # directly behind: point down
    scale = min((cx - margin) / abs(dx) if dx else math.inf, (cy - margin) / abs(dy) if dy else math.inf)
    return cx + dx * scale, cy + dy * scale, False, math.atan2(dy, dx)

def focus_neighbour(rects, current, direction):
    """Gamepad or keyboard focus navigation. rects: {id: (x, y, w, h)}; direction: (1,0),(−1,0),(0,1),(0,−1).
    Picks the nearest widget in that direction, preferring ones lined up with the current widget."""
    cx, cy = rects[current][0] + rects[current][2] / 2, rects[current][1] + rects[current][3] / 2
    best, best_cost = None, math.inf
    for key, (x, y, w, h) in rects.items():
        if key == current: continue
        dx, dy = x + w / 2 - cx, y + h / 2 - cy
        along = dx * direction[0] + dy * direction[1]
        across = abs(dx * direction[1]) + abs(dy * direction[0])
        if along <= 1e-6: continue
        cost = along + 2 * across
        if cost < best_cost: best, best_cost = key, cost
    return best
def text_fits(chars, avg_char_width, box_width, expansion=1.35):
    """Rough check that a string still fits after translation (German and others run ~35% longer)."""
    return chars * avg_char_width * expansion <= box_width
def format_time(seconds):
    s = max(0, int(seconds)); return f'{s // 60}:{s % 60:02d}'
