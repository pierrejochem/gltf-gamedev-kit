"""Needs numpy."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import numpy as np
except ImportError:
    print("make_material: skipped (no numpy)"); np = None
if np is not None:
    import make_material as mm
    flat = mm.normal_map(np.zeros((8, 8)), 1.0)
    assert (flat == [128, 128, 255]).all(), flat[0, 0]
    ramp = np.tile(np.linspace(0, 1, 8), (8, 1))                  # rises to the right
    assert mm.normal_map(ramp, 1.0)[4, 4, 0] < 128                # so the normal leans left
    assert mm.normal_map(ramp.T[::-1], 1.0)[4, 4, 1] < 128        # rises to the top: leans down (glTF, +Y up)

    with tempfile.TemporaryDirectory() as tmp:
        for name in mm.PRESETS:
            maps = mm.generate(name, 128, seed=3)
            assert set(maps) == {"basecolor", "normal", "orm", "height"}, name
            for key, img in maps.items():
                assert img.dtype == np.uint8 and img.shape[:2] == (128, 128), (name, key)
                # seamless: the step across the wrapped edge is no bigger than the steps inside
                f = img.astype(float)
                for axis in (0, 1):
                    inner = np.abs(np.diff(f, axis=axis)).mean(axis=1 - axis).max()
                    wrap = np.abs(f.take(0, axis) - f.take(-1, axis)).mean()
                    assert wrap <= inner * 1.25 + 1, (name, key, axis, wrap, inner)
            n = maps["normal"].astype(float) / 127.5 - 1
            assert n[..., 2].min() > 0 and abs(np.linalg.norm(n, axis=2) - 1).max() < 0.03, name
            assert maps["basecolor"].std() > 1, name
            metal = maps["orm"][..., 2].mean()
            assert metal > 200 if name == "metal" else metal < 200 if name == "rust" else metal == 0, (name, metal)
        assert (mm.generate("stone", 64, seed=1)["basecolor"] == mm.generate("stone", 64, seed=1)["basecolor"]).all()
        assert (mm.generate("stone", 64, seed=1)["basecolor"] != mm.generate("stone", 64, seed=2)["basecolor"]).any()
        files = mm.write("wood", tmp, 64)
        assert sorted(os.path.basename(f) for f in files) == ["wood_basecolor.png", "wood_height.png", "wood_normal.png", "wood_orm.png"]
        assert all(open(f, "rb").read(8) == b"\x89PNG\r\n\x1a\n" for f in files)
    print("make_material: all checks passed")

import runpy
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "selftest_scans.py"), run_name="__main__")
