import os, tempfile, frametime as f

steady = [16.0] * 990 + [50.0] * 10
s = f.summarize(steady, budget_ms=16.7)
assert s["frames"] == 1000 and s["median_ms"] == 16.0 and s["p99_ms"] == 16.0 and s["max_ms"] == 50.0
assert abs(s["low_1pct_fps"] - 20.0) < 1e-6 and s["hitches"] == 10 and s["over_budget_pct"] == 1.0 and s["pass"]
assert not f.summarize([20.0] * 100, budget_ms=16.7)["pass"]
assert f.bound([16.0] * 10, cpu=[15.0] * 10, gpu=[7.0] * 10) == "CPU"
assert f.bound([16.0] * 10, cpu=[5.0] * 10, gpu=[15.0] * 10) == "GPU"
assert f.bound([16.7] * 10, cpu=[3.0] * 10, gpu=[4.0] * 10) == "not limited (vsync or a frame cap)"
with tempfile.TemporaryDirectory() as tmp:
    p = os.path.join(tmp, "run.csv")
    with open(p, "w") as out:
        out.write("frame_ms,cpu_ms,gpu_ms\n" + "16,15,7\n" * 20)
    frames, cpu, gpu = f.load(p)
    assert frames == [16.0] * 20 and cpu == [15.0] * 20 and gpu == [7.0] * 20
    with open(p, "w") as out:
        out.write("16.5\n17.5\n")
    assert f.load(p) == ([16.5, 17.5], [], [])
assert f.compare(f.summarize([20.0] * 50), f.summarize([16.0] * 50))["p99_ms"] == -4.0
print("frametime: all checks passed")
