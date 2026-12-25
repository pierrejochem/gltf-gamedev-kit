# Production

## Rig
Root at the ground between the feet; pelvis, 3 spine, neck, head; clavicle, upper arm, forearm,
hand, 2 twist bones per limb segment; fingers; weapon bone under the right hand; IK target bones;
camera bone. Max 4 influences for portability. Metres, +Y up, facing +Z.

## Clip names
`<view>_<weapon>_<stance>_<action>_<dir>`, e.g. `tp_rifle_stand_run_fl`, `fp_pistol_ads_fire`.
Looping clips end with `_loop` (Godot reads it).

## Minimum set
Locomotion: idle, walk, run (8 dirs), sprint, crouch idle/move, jump start/air/land, turn L/R 90.
Per weapon, both views: idle, ads, fire, reload full, reload tactical, equip, holster, melee, throw.
Reactions: flinch 4 dirs, death 4 dirs.

## glTF specifics
Curves and events are not in the format: put foot contacts and reload markers in `extras` or a
sidecar JSON {clip, time, event}. Sockets are empty nodes. Additive is a runtime concept.
Export baked keys; check with `glbtool.py info`.

## Engine tools (verify against installed version)
| Need | Godot 4.8 | three.js |
|---|---|---|
| Blending | AnimationTree, AnimationNodeBlendSpace2D | AnimationMixer weights, AnimationUtils.makeClipAdditive |
| IK | TwoBoneIK3D, FABRIK3D, CCDIK3D | CCDIKSolver, or own two-bone solver |
| Look / aim | LookAtModifier3D, AimModifier3D | own |
| Secondary | SpringBoneSimulator3D, PhysicalBoneSimulator3D | own springs |
| Custom | SkeletonModifier3D | edit bones after mixer.update |
| Retarget | RetargetModifier3D, SkeletonProfile | SkeletonUtils.retargetClip |

## Review checklist
Feet slide? Pops on any transition? Elbows/knees flip at full extension? Off hand stays on grip?
Muzzle points at crosshair hit? Hitboxes match visible pose for others? Looks right at 30 and
144 fps? Silhouette readable at 40 m? Camera motion can be reduced?
