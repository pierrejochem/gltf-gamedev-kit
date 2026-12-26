# Rigs, retargeting, generated clips

## Humanoid bones
Hips, spine, chest, neck, head; per side upper arm, forearm, hand, upper leg, lower leg, foot, toe.
Names differ: Mixamo `LeftUpLeg/LeftLeg`, Unreal `thigh_l/calf_l`, VRM `J_Bip_L_UpperLeg`.
`motion.py` and the viewer map these; numbered rigs (`leg_joint_L_1`) need renaming.

## Retargeting
- Copy rotations relative to the rest pose, not raw local rotations: rest poses and bone axes differ.
  local = parentRest^-1 * delta * parentRest * boneRest, with delta in model space.
- Align rest poses first (T against A pose is about 40-50 degrees at the shoulder).
- Scale hip translation by the ratio of leg lengths, then measure speed again.
- Engines: Godot retargets on import with a bone map; Unreal IK Retargeter; Unity Humanoid avatar.

## Clips for a rig that has none
The viewer generates idle, walk, run and jump when a humanoid rig has no walk or run clip: swings
around the character's side axis, arms lowered from the rest pose. They show that skinning,
proportions and speed work. They are placeholders: no toe roll, weight shift or foot lock.

## Export checks (glTF)
+Y up, faces +Z, metres, one skin, clips named `idle`, `walk`, `run`, `jump`, `walk_back`,
`walk_left`, `walk_right`, the loop's last key equal to its first.
