#!/usr/bin/env python3
"""Seamless PBR texture sets for glTF: basecolor, normal (+Y), ORM and height. Needs numpy.

    python3 make_material.py leather --size 2048 --out textures/
"""
import argparse, os, struct, zlib
import numpy as np

def noise(size, rng, scale, stretch=(1.0, 1.0)):
    """Tileable noise in 0..1. White noise band-passed in frequency space wraps by construction.
    scale: features across the tile. stretch: (x, y) frequency multipliers for grain."""
    fy = np.fft.fftfreq(size)[:, None] * size * stretch[1]
    fx = np.fft.rfftfreq(size)[None, :] * size * stretch[0]
    r = np.hypot(fx, fy) / scale
    band = r * np.exp(1 - r)
    out = np.fft.irfft2(np.fft.rfft2(rng.standard_normal((size, size))) * band, s=(size, size))
    return np.clip(out / (out.std() * 5) + 0.5, 0, 1)

def fbm(size, rng, scale, octaves=4, gain=0.55, stretch=(1.0, 1.0)):
    total, amp, norm = 0, 1.0, 0
    for i in range(octaves):
        s = min(scale * 2 ** i, size / 3)
        total = total + noise(size, rng, s, stretch) * amp; norm += amp; amp *= gain
    return total / norm

def cells(size, rng, count):
    """Tileable Worley noise: distance to the nearest (f1) and second (f2) jittered point, in cell units."""
    jx, jy = rng.random((count, count)), rng.random((count, count))
    y, x = (np.mgrid[0:size, 0:size] + 0.5) / size * count
    ix, iy = x.astype(int), y.astype(int)
    f1 = np.full((size, size), 9.0); f2 = f1.copy()
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            cx, cy = (ix + ox) % count, (iy + oy) % count
            d = np.hypot(ix + ox + jx[cy, cx] - x, iy + oy + jy[cy, cx] - y)
            f2 = np.where(d < f1, f1, np.minimum(f2, d)); f1 = np.minimum(f1, d)
    return f1, f2

def normal_map(height, strength):
    """height: 0..1, image rows run downwards. Returns glTF / OpenGL style (+Y up) RGB bytes."""
    h = height * strength * height.shape[0] / 64
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2
    dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) / 2            # towards the top of the image
    n = np.dstack([-dx, -dy, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return np.clip(np.rint((n + 1) * 127.5), 0, 255).astype(np.uint8)

def mix(a, b, t):
    return np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * np.clip(t, 0, 1)[..., None]

def smooth(lo, hi, v):
    t = np.clip((v - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)

# each preset returns colour (sRGB 0..255), height (0..1), roughness, metallic, bump strength
def skin(s, rng):
    f1, f2 = cells(s, rng, 48)
    pore = smooth(0.0, 0.35, f1); blotch = fbm(s, rng, 4)
    col = mix((196, 140, 112), (222, 170, 142), blotch)
    col = mix(col, (176, 100, 88), smooth(0.55, 0.8, fbm(s, rng, 9)) * 0.45) * (0.94 + 0.06 * pore)[..., None]
    height = 0.5 * pore + 0.25 * smooth(0.0, 0.2, f2 - f1) + 0.25 * fbm(s, rng, 24)
    return col, height, 0.48 + 0.14 * fbm(s, rng, 16), 0.0, 0.5

def leather(s, rng):
    f1, f2 = cells(s, rng, 28)
    grain = smooth(0.02, 0.3, f2 - f1); wear = smooth(0.55, 0.75, fbm(s, rng, 3))
    col = mix((48, 28, 18), (104, 62, 36), fbm(s, rng, 6))
    col = mix(col, (150, 104, 68), wear * 0.5) * (0.75 + 0.25 * grain)[..., None]
    return col, 0.75 * grain + 0.25 * fbm(s, rng, 40), 0.62 - 0.22 * wear + 0.1 * (1 - grain), 0.0, 0.9

def fabric(s, rng):
    threads = 64
    y, x = np.mgrid[0:s, 0:s] / s * threads
    warp = np.abs(np.sin(np.pi * x)); weft = np.abs(np.sin(np.pi * y))
    over = ((np.floor(x) + np.floor(y)) % 2).astype(float)
    height = np.where(over > 0, warp * (0.6 + 0.4 * weft), weft * (0.6 + 0.4 * warp))
    height = height * 0.85 + 0.15 * fbm(s, rng, 40)
    col = mix((38, 52, 74), (72, 92, 120), fbm(s, rng, 5)) * (0.7 + 0.3 * height)[..., None]
    return col, height, 0.85 + 0.1 * fbm(s, rng, 8), 0.0, 0.7

def metal(s, rng):
    brush = fbm(s, rng, 40, stretch=(8.0, 1.0)); dent = fbm(s, rng, 3)
    scratch = smooth(0.74, 0.86, noise(s, rng, 30, (1.0, 6.0)))
    col = mix((150, 153, 158), (196, 198, 202), brush * 0.7 + dent * 0.3) + scratch[..., None] * 30
    return col, 0.3 * brush + 0.7 * dent - 0.25 * scratch, 0.28 + 0.2 * brush + 0.1 * dent, 1.0, 0.25

def rust(s, rng):
    mask = smooth(0.47, 0.56, fbm(s, rng, 4, 6, 0.65)); pit = fbm(s, rng, 30)
    col = mix(mix((112, 116, 122), (160, 162, 165), fbm(s, rng, 8)), mix((86, 40, 20), (168, 88, 36), pit), mask)
    return col, 0.5 + 0.5 * mask * pit - 0.1 * (1 - mask), 0.38 + 0.5 * mask, 1.0 - mask, 0.8

def stone(s, rng):
    base = fbm(s, rng, 4, 6, 0.6); f1, f2 = cells(s, rng, 7)
    crack = 1 - smooth(0.0, 0.06 , f2 - f1 + 0.08 * (fbm(s, rng, 24) - 0.5))
    col = mix((78, 76, 72), (158, 152, 140), base)
    col = mix(col, (62, 70, 44), smooth(0.6, 0.75, fbm(s, rng, 5)) * 0.6) * (1 - 0.45 * crack)[..., None]
    return col, np.clip(0.8 * base + 0.2 * fbm(s, rng, 40) - 0.35 * crack, 0, 1), 0.8 + 0.15 * fbm(s, rng, 12), 0.0, 1.6

def wood(s, rng):
    y, x = np.mgrid[0:s, 0:s] / s                             # grain runs down the image
    bend = fbm(s, rng, 2, 3, stretch=(1.0, 3.0))
    rings = (0.5 + 0.5 * np.sin(2 * np.pi * (x * 14 + 1.1 * bend))) ** 3          # thin dark late wood
    fibre = fbm(s, rng, 60, 3, stretch=(10.0, 1.0)); broad = fbm(s, rng, 3, stretch=(3.0, 1.0))
    col = mix((126, 84, 48), (176, 132, 84), broad)
    col = mix(col, (84, 52, 30), rings * 0.75) * (0.86 + 0.28 * fibre)[..., None]
    return col, 0.6 * fibre + 0.4 * (1 - rings), 0.55 + 0.2 * fibre, 0.0, 0.6

def plastic(s, rng):
    f = fbm(s, rng, 60); broad = fbm(s, rng, 3)
    col = mix((172, 36, 32), (190, 46, 40), broad)
    return col, f, 0.34 + 0.12 * broad, 0.0, 0.12

PRESETS = {f.__name__: f for f in (skin, leather, fabric, metal, rust, stone, wood, plastic)}

def generate(name, size=1024, seed=0):
    colour, height, rough, metallic, strength = PRESETS[name](size, np.random.default_rng(seed))
    height = np.clip(height, 0, 1)
    ao = np.ones_like(height)
    for radius in (size // 128 or 1, size // 32 or 2):          # darker where lower than the surroundings
        around = sum(np.roll(height, (dy * radius, dx * radius), (0, 1)) for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0))) / 4
        ao -= np.clip(around - height, 0, 1) * 0.6
    byte = lambda v: np.clip(np.rint(v), 0, 255).astype(np.uint8)
    full = lambda v: np.broadcast_to(np.asarray(v, float), height.shape)
    return {"basecolor": byte(colour), "normal": normal_map(height, strength),
            "orm": byte(np.dstack([full(ao), full(rough), full(metallic)]) * 255), "height": byte(height * 255)}

def write_png(path, img):
    h, w = img.shape[:2]; colour = 0 if img.ndim == 2 else 2
    raw = b"".join(b"\x00" + img[row].tobytes() for row in range(h))
    chunk = lambda tag, data: struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, colour, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))

def write(name, out, size=1024, seed=0):
    os.makedirs(out, exist_ok=True)
    files = []
    for key, img in generate(name, size, seed).items():
        files.append(os.path.join(out, f"{name}_{key}.png")); write_png(files[-1], img)
    return files

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("preset", choices=[*PRESETS, "all"])
    p.add_argument("--out", default="textures"); p.add_argument("--size", type=int, default=1024); p.add_argument("--seed", type=int, default=0)
    a = p.parse_args()
    for preset in (PRESETS if a.preset == "all" else [a.preset]):
        print("\n".join(write(preset, a.out, a.size, a.seed)))
