# Bots (computer-controlled players)

ai.md covers enemies designed as opponents. A bot stands in for a player: same character, same
rules. Code in backticks: `scripts/game_bots.py`. Godot: skill godot-gltf (`bot_navigator.gd`).

## What bots are for
| Use | Needs |
|---|---|
| Fill empty slots, offline play, practice | believable and fair, adjustable skill |
| Tutorials and onboarding matches | predictable, forgiving |
| Automated playtests of maps and balance | coverage, speed, no need to look human |
| Load and soak tests | cheap, many per machine, real network path |
| Regression tests in CI | deterministic from a seed |

## Architecture
perception -> memory -> goal selection -> navigation and aim -> **input command**.
The bot outputs the same command structure as a player's controller (`bot_command`): move,
look deltas, buttons. It runs through the same movement, weapon and (as a client or
server-side) network code. Benefits: no special cases, no rule-breaking abilities, and the bot
exercises the real game in tests. Seed its random generator (`Pcg32`) for replayable matches.

## Perception and memory
- Only what a player could know: enemies inside the view cone with line of sight (`can_see`
  with the skill's field of view), sounds within range, teammates' callouts, damage direction.
- `TargetMemory`: last seen position with confidence that fades; bots search there, then give up.
- Reading true positions through walls is what makes bots feel like cheaters. Do not.

## Aiming like a person
`AimModel`: reaction time before responding to a new target, limited turn speed with a soft
landing, an aim point offset by an error that is re-rolled a few times per second and grows
with the target's angular speed. `BurstFire` adds bursts and pauses.
Also: aim at the body more often than the head, lose accuracy while moving or being hit,
do not track through smoke or walls, miss the first shot on a surprise.

## Skill levels
`SKILLS` (easy, normal, hard) and `lerp_skill(0..1)` for anything between:

| Parameter | Easy | Normal | Hard |
|---|---|---|---|
| Reaction time (s) | 0.60 | 0.35 | 0.22 |
| Turn rate (deg/s) | 140 | 260 | 420 |
| Aim error (deg) | 5.0 | 2.5 | 1.0 |
| Memory (s) | 3 | 6 | 10 |

Starting values. Human visual reaction is roughly 0.2-0.3 s, so nothing below about 0.2.
Simulated duels (`python3 scripts/simulate.py duels`, two strafing bots at 20 m, 300 each): hard
beats normal 97%, normal beats easy 96%, equal levels split evenly. The three presets are
therefore far apart: offer steps in between with `lerp_skill`, and rerun the simulation with
your weapon damage, fire rate and distances after changing any parameter.
Difficulty also changes decisions: easy bots reload in the open, push alone and forget flanks;
hard bots use cover, trade, and play the objective. Never scale difficulty with extra health or
damage in a mode where bots replace players.
Adaptive difficulty: move the level slowly towards a target win rate; never mid-fight.

## Decisions
`choose_goal` scores goals by utility: retreat, engage, resupply, objective, hunt, roam.
Add small random noise so bots differ, and commitment (keep a goal for a few seconds) so they
do not dither. Team play: assign roles (attack, defend, support) from the mode's state, share
target memory with a delay, avoid stacking on one route, revive and trade.

## Navigation
- Navmesh paths plus links for jumps, drops, ladders, doors; annotate areas (crouch, danger).
- Follow with `PathFollower`; on `stuck`: repath, jump, back off, then abandon the goal.
- Vary routes: pick among the best few paths, weighted, so bots are not predictable.
- Movement skills (strafe while fighting, peek, slide) come from the same inputs players have.
- Map knowledge: precomputed cover points, choke and overwatch spots, objective approaches
  (the level analysis in level-design.md produces most of them).

## Machine-learned and language-model bots
- Imitation learning from recorded matches and reinforcement learning (Unity ML-Agents, Unreal
  Learning Agents, custom) can produce strong, human-like movement and aim. Costs: training
  infrastructure, retraining after every balance change, hard-to-debug behaviour, inference
  budget per bot. Common shipped compromise: learned low-level skills under scripted goals.
- Language models can plan or talk (strategy every few seconds, banter, coaching) but must
  never sit in the per-frame loop or bypass game rules: they pick among the same goals, with a
  timeout and a scripted fallback, and their text is filtered like player chat.

## Bots as testers
- Coverage bots walk the whole navmesh and report where they get stuck or fall out of the world.
- Match bots at mixed skills produce heatmaps, round lengths and win rates per side for every
  map change (level-design.md), thousands of matches overnight at faster than real time when
  the simulation runs headless at a fixed step.
- Load bots connect as real clients with scripted input to fill servers.
- Keep failing seeds as regression tests.

## Fairness and honesty
Label bots as bots where players care (ranked, purchases, social features). Bots must not
farm rewards. Give them names that cannot be mistaken for real people's.
