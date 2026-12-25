---
name: fps-character-animation
description: Use when designing, implementing or debugging character animation for first-person or third-person shooters - viewmodel arms, full-body awareness, locomotion blending, aim offsets, IK, recoil, hit reactions, network replication, human-like movement.
---

# Shooter character animation

Works in any language or engine. Asset side is glTF 2.0 (skills gltf-format, gltf-runtime).

| Need | File |
|---|---|
| Views (first person, full body, third person, others) and replication | references/perspectives.md |
| Layer stack, locomotion, aim, IK, weapons, human-like detail | references/movement.md |
| Clip list, rig, naming, export, engine tools, review checklist | references/production.md |
| Tested code | scripts/fps_anim.py (`python3 scripts/selftest.py`) |

## Principles
1. Gameplay owns position, aim and hit timing; animation follows. Root motion only for committed
   moves (vault, mantle, takedown).
2. Input response beats realism in first person: start the pose change on the same frame.
3. One state, many views: every perspective reads the same gameplay state and events.
4. Build in layers, each switchable for debugging.
5. Human feel comes from timing: anticipation, weight shift, overshoot, settle, asymmetry.
