#!/usr/bin/env python3
"""Judges a recorded run. Stdlib only.
usage: python3 frametime.py run.csv [--budget 16.7] [--baseline before.csv]
The file holds one frame time in ms per line, or a header with frame_ms and optionally cpu_ms, gpu_ms.
Exit code 1 when the 99th percentile is over budget, so it can gate CI.
"""
import argparse, csv, json, sys

def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = [r for r in csv.reader(f) if r]
    if not rows:
        raise ValueError("%s is empty" % path)
    try:
        float(rows[0][0]); names, data = ["frame_ms"], rows
    except ValueError:
        names, data = [n.strip() for n in rows[0]], rows[1:]
    if "frame_ms" not in names or not data:
        raise ValueError("%s needs a frame_ms column with rows" % path)
    col = lambda name: [float(r[names.index(name)]) for r in data] if name in names else []
    return col("frame_ms"), col("cpu_ms"), col("gpu_ms")

def percentile(values, q):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, max(0, int(-(-q * len(ordered) // 100)) - 1))]

def summarize(frames, budget_ms=16.7):
    median, worst = percentile(frames, 50), sorted(frames, reverse=True)
    slowest = worst[:max(1, len(frames) // 100)]
    return {"frames": len(frames), "median_ms": median, "p95_ms": percentile(frames, 95), "p99_ms": percentile(frames, 99),
            "max_ms": worst[0], "avg_fps": 1000 * len(frames) / sum(frames), "low_1pct_fps": 1000 * len(slowest) / sum(slowest),
            # a hitch is a frame well above its neighbours' typical time: what players feel
            "hitches": sum(1 for v in frames if v > max(2 * median, budget_ms * 1.5)),
            "over_budget_pct": 100 * sum(1 for v in frames if v > budget_ms) / len(frames),
            "budget_ms": budget_ms, "pass": percentile(frames, 99) <= budget_ms}

def bound(frames, cpu, gpu):
    """Which side limits the frame rate, from median times."""
    if not cpu or not gpu:
        return "unknown: record cpu_ms and gpu_ms"
    frame, c, g = percentile(frames, 50), percentile(cpu, 50), percentile(gpu, 50)
    if max(c, g) < frame * 0.75:
        return "not limited (vsync or a frame cap)"
    return "CPU" if c > g else "GPU"

def compare(before, after):
    return {k: round(after[k] - before[k], 3) for k in ("median_ms", "p99_ms", "low_1pct_fps", "hitches")}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--budget", type=float, default=16.7); ap.add_argument("--baseline")
    a = ap.parse_args()
    frames, cpu, gpu = load(a.run)
    report = summarize(frames, a.budget)
    report["limited_by"] = bound(frames, cpu, gpu)
    if a.baseline:
        report["change_from_baseline"] = compare(summarize(load(a.baseline)[0], a.budget), report)
    print(json.dumps({k: round(v, 2) if isinstance(v, float) else v for k, v in report.items()}, indent=1))
    sys.exit(0 if report["pass"] else 1)

if __name__ == "__main__":
    main()
