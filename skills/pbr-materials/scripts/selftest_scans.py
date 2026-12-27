"""Offline tests for scanned_assets.py and photo_to_pbr.py."""
import hashlib, json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scanned_assets as sa

def entry(data, url): return {"url": url, "size": len(data), "md5": hashlib.md5(data).hexdigest()}
files = {f"https://dl.polyhaven.org/{n}": n.encode() for n in ("d.jpg", "n.jpg", "arm.jpg", "m.gltf", "m.bin", "s.hdr")}
e = lambda n: entry(files[f"https://dl.polyhaven.org/{n}"], f"https://dl.polyhaven.org/{n}")
api = {"/assets?t=textures": {"brown_leather": {"name": "Brown Leather", "tags": ["worn"], "categories": ["leather"], "download_count": 9, "dimensions": [800, 800]},
                              "red_brick": {"name": "Red Brick", "tags": ["wall"], "categories": ["brick"], "download_count": 50}},
       "/files/brown_leather": {"Diffuse": {"2k": {"jpg": e("d.jpg")}}, "nor_gl": {"2k": {"jpg": e("n.jpg")}}, "arm": {"2k": {"jpg": e("arm.jpg")}}},
       "/info/brown_leather": {"type": 1, "dimensions": [800, 800]},
       "/files/old_chair": {"gltf": {"2k": {"gltf": {**e("m.gltf"), "include": {"textures/x.bin": e("m.bin")}}}}},
       "/info/old_chair": {"type": 2},
       "/files/studio": {"hdri": {"2k": {"hdr": e("s.hdr")}}}, "/info/studio": {"type": 0},
       "/files/bad": {"gltf": {"2k": {"gltf": {**e("m.gltf"), "include": {"../../evil": e("m.bin")}}}}}, "/info/bad": {"type": 2}}
def fake(url):
    return json.dumps(api[url[len(sa.API):]]).encode() if url.startswith(sa.API) else files[url]

assert [h["id"] for h in sa.search("leather", "textures", fake)] == ["brown_leather"]
with tempfile.TemporaryDirectory() as tmp:
    got = sa.get("brown_leather", tmp, "2k", fake)
    assert sorted(os.path.relpath(f, tmp) for f in got["files"]) == ["brown_leather_basecolor.jpg", "brown_leather_normal.jpg", "brown_leather_orm.jpg"], got
    assert got["tile_metres"] == 0.8 and json.load(open(os.path.join(tmp, "brown_leather.json")))["license"] == "CC0-1.0"
    assert sorted(os.path.relpath(f, tmp) for f in sa.get("old_chair", tmp, "2k", fake)["files"]) == ["old_chair.gltf", "textures/x.bin"]
    assert sa.get("studio", tmp, "2k", fake)["files"][0].endswith("studio.hdr")
    for bad in ("bad", "../up"):
        try: sa.get(bad, tmp, "2k", fake); raise AssertionError("accepted " + bad)
        except ValueError: pass
    files["https://dl.polyhaven.org/d.jpg"] = b"tampered"
    try: sa.get("brown_leather", tmp, "2k", fake); raise AssertionError("accepted a wrong checksum")
    except ValueError: pass

try:
    import numpy as np
    from PIL import Image
except ImportError:
    print("scanned_assets: passed; photo_to_pbr: skipped (no numpy or Pillow)"); sys.exit(0)
import photo_to_pbr as pp
with tempfile.TemporaryDirectory() as tmp:
    rng = np.random.default_rng(0)
    light = np.linspace(0.4, 1.0, 320)[None, :, None]                  # one side of the photo is darker
    photo = (rng.integers(90, 200, (240, 320, 1)) * light * np.array([1.0, 0.7, 0.5])).astype(np.uint8)
    Image.fromarray(photo).save(os.path.join(tmp, "p.png"))
    out = pp.convert(os.path.join(tmp, "p.png"), tmp, "wall", size=128, roughness=0.6)
    maps = {k: np.asarray(Image.open(os.path.join(tmp, f"wall_{k}.png"))).astype(float) for k in ("basecolor", "normal", "orm", "height")}
    assert len(out) == 4 and all(m.shape[:2] == (128, 128) for m in maps.values())
    base = maps["basecolor"]
    assert abs(base[:, :32].mean() - base[:, -32:].mean()) < 8, "lighting gradient left in"
    for axis in (0, 1):
        wrap = np.abs(base.take(0, axis) - base.take(-1, axis)).mean()
        assert wrap <= np.abs(np.diff(base, axis=axis)).mean() * 1.3, (axis, wrap)
    assert abs(maps["orm"][..., 1].mean() / 255 - 0.6) < 0.05 and maps["orm"][..., 2].max() == 0
print("scanned_assets and photo_to_pbr: all checks passed")
