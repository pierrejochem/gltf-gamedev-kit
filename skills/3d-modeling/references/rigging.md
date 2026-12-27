# Rigging and skinning

## Skeleton the builder writes
hips, spine, chest, neck, head, eye.L/R; clavicle, upper_arm, forearm, hand, thumb1-2, index1-2,
middle1-2, ring1-2, pinky1-2; thigh, shin, foot, toe (each `.L` / `.R`). Left is +X.

## Skin weights
- At most 4 influences per vertex for engines and glTF (`JOINTS_0` only), normalised.
- Heat weights need a closed, clean mesh; fill what they miss from the nearest bone.
- Test by posing, not by reading numbers: elbow and knee at 110 degrees, arms overhead, a deep twist,
  a fist. Candy-wrapper forearms need twist bones; collapsing shoulders need corrective shapes.

## Faces
Game faces use shape keys (ARKit's 52 names are the common set) or a bone face rig. Name them before
modelling. glTF stores them as morph targets; keep the count low on mobile.

## Retargeting
Unreal and Unity map bones by name or by a humanoid definition: map once per skeleton and keep the
rest pose documented. Mixamo and Mannequin clips need retargeting, not renaming alone.
