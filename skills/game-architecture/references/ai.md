# Game AI

Functions in backticks: `scripts/game_systems.py` (pathfinding `astar`: `scripts/game_core.py`).

## Layers
sense (perception) -> decide (what to do) -> plan (path, target, cover) -> act (movement, animation, weapon).
Keep them separate: designers tune decisions, engineers optimize sensing and movement.

## Decision models
| Model | Use when | Cost |
|---|---|---|
| State machine | up to about 7 clear states (patrol, chase, attack) | transitions explode beyond that |
| Hierarchical state machine | states share behaviour (all "combat" states react to grenades) | more structure |
| Behaviour tree (`sequence`, `selector`) | authored, readable priorities; most action games | reactive interrupts need care |
| Utility scoring (`utility_choose`) | many competing options, smooth trade-offs | tuning curves; harder to predict |
| GOAP / HTN (`goap_plan`) | long action chains, emergent solutions | planning time; debugging |

Combine: a behaviour tree for structure with utility scoring to pick targets and positions is common.

## Perception
- Sight: distance, then view cone, then one line-of-sight ray (`can_see`). Test head and chest.
- Hearing: events with a radius (footstep 8 m, gunshot 60 m), reduced through walls.
- Fill an awareness meter instead of detecting instantly (`awareness`); show it to the player
  in stealth games. Remember the last known position and search there.
- Share knowledge between squad members with a delay.

## Movement
- Global path: A* on a navmesh or grid, smoothed (see maps.md).
- Local steering: `seek`, `arrive` (no overshoot), `separation`; engines offer RVO avoidance.
- Repath on a timer and when the target moves far, not every frame.
- Stuck detection: no progress for a second -> repath, then teleport or give up.

## Combat
- Aim: lead moving targets (`intercept_time`), arc for grenades (`launch_angles`).
- Fairness: reaction delay (0.2-0.5 s), aim error that shrinks while the target stays visible,
  first shot misses, no knowledge the AI could not have sensed.
- Limit simultaneous attackers with tokens: an enemy needs a token to attack; others reposition.
- Cover: score candidate points (`cover_score`): blocks the threat's line of fire, near, not flanked.
  Precompute cover points at level build time.
- Barks (short voice lines) tell the player what the AI is doing: "reloading", "flanking".

## Performance
- Budget AI per frame; update each agent every N frames, staggered; closer and visible agents more often.
- Cap ray casts and path requests per frame; queue the rest.
- AI level of detail: distant agents skip animation and steering, far ones are simulated abstractly.

## Debugging
Draw everything: current state, target, path, sight cone, scores of each option, last known
position. Record decisions in a ring buffer per agent. Seed the AI's random generator so a bad
decision can be replayed.

## Difficulty
Tune reaction time, accuracy, aggression and health before damage. Easier should mean more
forgiving, not dumber. Avoid hidden cheating that players can notice.
