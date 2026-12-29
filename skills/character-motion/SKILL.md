---
name: character-motion
description: Use when characters or NPCs move wrongly: foot sliding, gait blending, turning, jumps, root motion, retargeting, rigs without walk clips.
---

# Character motion

Third person, NPCs and any humanoid. Shooter arms, weapons and aiming: fps-character-animation.

| Need | File |
|---|---|
| Blending, foot sliding, root motion, turns, jumps, states | references/locomotion.md |
| Bone names, rest poses, retargeting, generated clips | references/retargeting.md |
| What a clip was made for: speed, stride, foot plant, missing bones | `python3 scripts/motion.py model.glb` |

## Method
1. Measure the clips first. Feet slide because movement speed and clip speed differ.
2. Decide who owns position: gameplay (usual) or root motion (committed moves).
3. One state machine: grounded, air, landing, committed action. Blend trees live inside states.
4. Check in the model viewer (skill web3d-gltf, assets/preview): blend percentages, feet, turning,
   then in the engine at the real frame rate.
5. Fix in this order: speed match, phase sync, transitions, then IK. IK hides errors, it does not
   remove them.

## Must hold in the running game
- Use motion-captured clips where available, match movement speed to the ground, plant feet with IK
  and blend every change: no sliding or sunken feet, joints within limits, no pose jumps, no hanging
  in the air. Record a trace and run check `motion` (skill kit-learning); NOT TESTED is not a pass.
- `motion` was tested only on synthetic walk cycles. A pass does not show that it looks natural:
  also watch a recording of walk, run, turn, stop and jump.

In Godot use the tested `locomotion_tree.gd` (skill godot-gltf).
