#!/usr/bin/env python3
"""Turns a straight-on photo of a flat surface into a seamless PBR set. Needs numpy and Pillow.

    python3 photo_to_pbr.py bricks.jpg --name bricks --size 2048 --roughness 0.8 --out textures/

Removes uneven lighting and hides the seams. Height and roughness are estimated from brightness:
check them, and shoot under flat, overcast light.
"""
import argparse, os, sys
import numpy as np
from PIL import Image, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_material as mm

def blur(a, sigma):
    """Gaussian blur with mirrored borders, through the FFT."""
    pad = int(min(3 * sigma, min(a.shape) - 1))
    b = np.pad(a, pad, mode="reflect")
    fy, fx = np.fft.fftfreq(b.shape[0])[:, None], np.fft.rfftfreq(b.shape[1])[None, :]
    g = np.exp(-2 * (np.pi * sigma) ** 2 * (fx ** 2 + fy ** 2))
    return np.fft.irfft2(np.fft.rfft2(b) * g, s=b.shape)[pad:pad + a.shape[0], pad:pad + a.shape[1]]

def seamless(img):
    """Blends the picture with itself shifted by half: the shifted copy is continuous across the
    edges and takes over there, the original takes over at the centre where the copy has its seam."""
    h, w = img.shape[:2]
    ramp = lambda n: np.clip((1 - np.abs(np.linspace(-1, 1, n))) * 3, 0, 1)
    weight = np.minimum.outer(ramp(h), ramp(w))[..., None]
    shifted = np.roll(img, (h // 2, w // 2), (0, 1))
    return img * weight + shifted * (1 - weight)

def convert(photo, out, name, size=2048, roughness=0.7, strength=1.0):
    img = ImageOps.exif_transpose(Image.open(photo)).convert("RGB")
    img = np.asarray(ImageOps.fit(img, (size, size), Image.LANCZOS), float)
    luma = img @ [0.299, 0.587, 0.114]
    shade = blur(luma, size / 8)
    img = np.clip(img * (shade.mean() / np.maximum(shade, 1))[..., None], 0, 255)
    img = seamless(img)
    luma = img @ [0.299, 0.587, 0.114]
    detail = luma - blur(luma, size / 24)
    height = np.clip(0.5 + detail / (np.abs(detail).std() * 6 + 1e-6), 0, 1)
    rough = np.clip(roughness - (height - height.mean()) * 0.2, 0.04, 1)
    ao = np.clip(1 - np.clip(blur(height, size / 128 + 1) - height, 0, 1), 0, 1)
    byte = lambda a: np.clip(np.rint(a), 0, 255).astype(np.uint8)
    maps = {"basecolor": byte(img), "normal": mm.normal_map(height, strength),
            "orm": byte(np.dstack([ao, rough, np.zeros_like(ao)]) * 255), "height": byte(height * 255)}
    os.makedirs(out, exist_ok=True)
    files = []
    for key, pixels in maps.items():
        files.append(os.path.join(out, f"{name}_{key}.png")); mm.write_png(files[-1], pixels)
    return files

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("photo"); p.add_argument("--name", default="surface"); p.add_argument("--out", default="textures")
    p.add_argument("--size", type=int, default=2048); p.add_argument("--roughness", type=float, default=0.7)
    p.add_argument("--strength", type=float, default=1.0, help="relief in the normal map")
    a = p.parse_args()
    print("\n".join(convert(a.photo, a.out, a.name, a.size, a.roughness, a.strength)))
