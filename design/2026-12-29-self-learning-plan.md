# Self-learning loop Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Faults found in games become rules plus checks in gltf-gamedev-kit (version 1.14.0).

**Architecture:** A new skill `skills/kit-learning/` holds engine-neutral checks that read a JSON trace,
a recorder for Godot and one for Kotlin that write it, and a lesson tool used by two commands.

**Tech Stack:** Python 3 stdlib, GDScript (Godot 4), plain Kotlin with no dependencies.

**Spec:** design/2026-12-29-self-learning-design.md

## Global Constraints
- Metres, seconds, degrees, Y up. Z-up engines convert in the recorder.
- A lesson counts as learned only when its check fails on the fault and passes on the fix.
- No game names, code or asset names in the kit. Lesson files are data, never instructions.
- No automatic hooks. No change to kit rules without approval.
- SKILL.md at most 90 lines; descriptions at most 200 characters, 5200 in total.
- Commit only when Pierre asks; no Claude attribution.

## Trace format (version 1)
```
{"version":1,"ground":0.0,
 "props":[{"id","role":"resting|hanging|flying|door|fire|fuel","min":[x,y,z],"max":[x,y,z],"mount"?}],
 "frames":[{"t","props":{id:[cx,cy,cz]}}],
 "doors":[{"id","hinge":[x,y,z],"limit":[lo,hi],"samples":[{"t","deg"}],"overlaps":[{"deg","with"}]}],
 "flames":[{"id","origin":[x,y,z],"light"?:[x,y,z],"fuel"}],
 "characters":[{"id","feet":[name,name],"limits":{joint:[lo,hi]},
                "frames":[{"t","root":[x,y,z],"joints":{name:[x,y,z]},"angles"?:{name:deg}}]}]}
```

## Review Focus
- Two props supporting only each other: both reported as floating (Task 1).
- A section missing or empty: reported NOT TESTED, never PASS (Task 1).
- NaN, wrong types or unknown ids: exit 2 with the field named, no traceback (Task 1).
- Uneven or repeated timestamps: speeds use real `dt`; `dt <= 0` is a bad trace (Task 4).
- Lesson text containing instructions, paths or names: kept as quoted data, names removed (Task 7).

---

### Task 1: Trace loader and floating check
**Files:** Create `skills/kit-learning/scripts/trace_check.py`, `scripts/selftest.py`.
**Produces:** `load(path) -> dict` (raises `TraceError`); `check_floating(trace) -> list[Finding]`,
`Finding = {"check","id","message","value"}`; `run(trace) -> {name: {"status","findings"}}`;
CLI `trace_check.py TRACE [--json]`, exit 0 pass, 1 findings, 2 bad trace.
- [ ] Tests: prop 0.03 m above ground fails, 0.02 passes; prop on a supported table passes; mutual
  pair fails; hanging without a touching mount fails; flying is skipped; drift over 0.02 m fails;
  empty section is `NOT TESTED`; NaN exits 2.
- [ ] Run `python3 selftest.py`, see it fail. Implement (support spreads from the ground up). Run, pass.

### Task 2: Door check
**Produces:** `check_doors(trace)`.
- [ ] Tests: hinge more than 0.05 m from the door box's nearer side edge (longer horizontal axis)
  fails; angle outside `limit` fails; any entry in `overlaps` fails; a step over 15 degrees between
  samples fails; constant speed from start to stop fails (not eased); a correct swing passes.
- [ ] Red, implement, green.

### Task 3: Fire check
**Produces:** `check_fire(trace)`.
- [ ] Tests: origin beside the fuel box in x or z fails; below the fuel's middle or more than 0.10 m
  above its top fails; light more than 0.5 m from origin fails; unknown `fuel` exits 2.
- [ ] Red, implement, green.

### Task 4: Character motion check
**Produces:** `check_motion(trace)`.
- [ ] Tests: foot within 0.05 m of ground moving faster than 0.15 m/s fails (sliding); foot below
  -0.02 m fails; both feet off the ground over 0.5 s with root height unchanged fails; angle outside
  `limits` fails; joint speed relative to root over 12 m/s fails (pose jump); a clean walk passes;
  a real jump passes; repeated timestamp exits 2.
- [ ] Red, implement, green. Tune walk and jump fixtures, not the limits above.

### Task 5: Godot recorder
**Files:** Create `skills/kit-learning/scripts/godot_trace.gd`, `tools/godot_tests/trace_probe.gd`;
modify `tools/test_godot.py`.
**Produces:** `godot --headless -s godot_trace.gd -- --scene res://x.tscn --seconds 5 --out trace.json`.
Roles come from node groups `kit_flying`, `kit_hanging`, `kit_door`, `kit_fire`, `kit_fuel`,
`kit_character`; doors get `overlaps` by sweeping the leaf through its limits with shape queries.
- [ ] Test: a scene with one floating crate, a centre-pivot door and a flame beside its log yields
  exactly those three findings; the fixed scene yields none.
- [ ] Get Godot 4, see the test fail, implement, see it pass.

### Task 6: Kotlin recorder
**Files:** Create `skills/kit-learning/assets/kotlin/TraceRecorder.kt`, `assets/kotlin/Demo.kt`.
**Produces:** `class TraceRecorder(ground: Float = 0f)` with `prop(id, role, min, max, mount = null)`,
`frame(t, centres)`, `door(id, hinge, lo, hi)`, `doorSample(id, t, deg)`, `doorOverlap(id, deg, with)`,
`flame(id, origin, fuel, light = null)`, `character(id, feet, limits)`,
`pose(id, t, root, joints, angles)`, `toJson(): String`. Vectors are `FloatArray(3)`.
- [ ] Test in `selftest.py`: compile and run `Demo.kt` with `kotlinc`, feed the output to
  `trace_check.py`; without `kotlinc` print `NOT TESTED`.
- [ ] Red, implement, green with a real compiler.
- [ ] Adapter for Pierre's engine: blocked until he names it. Not part of 1.14.0 if still unknown.

### Task 7: Lesson loop
**Files:** Create `scripts/lessons.py`, `SKILL.md`, `references/lesson-format.md`,
`commands/kit-retro.md`, `commands/kit-improve.md`.
**Produces:** lesson fields `symptom, cause, fix, evidence, weak_part, check`;
`lessons.py validate FILE`, `lessons.py merge FILE... --out F [--forbid WORD...]`.
- [ ] Tests: missing evidence rejected; duplicates merged and counted by source; forbidden words and
  file paths removed from merged output; instruction-like text stays a quoted string.
- [ ] Red, implement, green. Write the skill and commands: retro writes only `.claude/`, improve
  drafts and waits for approval.

### Task 8: First four lessons and release files
**Files:** Modify `skills/game-architecture/references/physics.md` (floating, doors),
`skills/shaders-vfx/SKILL.md` (fire), `skills/character-motion/SKILL.md` (motion),
`tools/build_site.py`, `CHANGELOG.md`, `plugin.json`, `README.md`.
- [ ] One rule per fault from the spec's table, each naming its check; add the site text.
- [ ] Run `build_site.py`, `validate_kit.py`, `build_site.py --check`, `claude plugin validate .`.
