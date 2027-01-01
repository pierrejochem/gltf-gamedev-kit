# Buildings without floating parts or holes

Check every building and level: `python3 scripts/building_check.py level.glb` (exit 1 = faults).

## Rules
1. **Give everything thickness.** Walls, floors and roofs are closed solids, never single planes. A plane
   has no back: it vanishes from one side and lets light through.
2. **One grid.** Pick a module (say 3 m) and a subgrid (0.25 m, 0.125 m for thickness). Every pivot and
   every length sits on it. Never scale a piece to make it fit.
3. **Cut openings by construction.** Build a wall with a door or window as closed segments: left, sill,
   lintel, right (`wall_boxes()` in building_check.py). Avoid booleans; if you use one, run the check.
4. **Corners.** One wall runs through and the other butts against it, or use a corner piece. Two walls that
   only meet at their centre lines leave a notch.
5. **Floors and roofs** reach at least to the inner face of the walls; let them overlap the walls rather
   than stop short. Give stairs solid steps or stringers that touch both levels.
6. **Support.** Everything traces down to the ground: on a floor, on a thing that stands, or fixed to a
   wall or ceiling. Place props by casting a ray down and setting the base on the hit, not by typed heights.
7. **Fix the asset, not the instance.** A slit at one joint is usually the piece's size or pivot.
8. **Collision follows what you see:** one closed collider per wall segment.

## Building in code (any engine)
Generate the boxes first, render and collide from the same list, and export that list to GLB for the check.
Place upper things from the measured top of the lower one: `y = support.max_y`.

## The check
| Finding | Means | Fix |
|---|---|---|
| floating | a piece touches neither the ground nor anything standing on it | snap it down or add the support |
| hole | an open edge: missing face, single plane or unjoined seam | close the mesh |
| gap | two building parts 2 mm to 5 cm apart | snap them to the grid |

Name nodes by what they are (`wall_01`, `window_glass`): names pick what may be open (`--open-ok`) and
what is checked for slits (`--structural`). Set `--ground` if the ground is not at 0.

It cannot see: a whole wall that is missing, a gap over 5 cm, overlapping faces that flicker, a thing
glued sideways to a wall that should rest on the floor, or skinned meshes. Walk through the level too.
At runtime, use the kit-learning recorders for things that fall, drift or open wrongly.
