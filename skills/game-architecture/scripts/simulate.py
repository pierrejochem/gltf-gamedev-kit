#!/usr/bin/env python3
"""Small simulations to tune numbers before real playtests.
usage: python3 simulate.py duels [N]          bot skill levels against each other
       python3 simulate.py matchmaking        queue time and match quality for the search window
Results are from a simplified model: use them to compare settings, not to predict a real game."""
import math, sys
from game_systems import Pcg32
from game_bots import SKILLS, AimModel, BurstFire
from game_online import make_matches, elo_expected

def duel(skill_a, skill_b, seed, distance=20.0, body_radius=0.3, hp=100, damage=25, strafe_deg_per_s=8.0, limit=20.0):
    """Two bots face each other at `distance` metres, strafing; returns 'a', 'b' or 'draw'."""
    rng = Pcg32(seed); half_angle = math.degrees(math.atan(body_radius / distance)); dt = 1 / 60
    bots = []
    for skill in (skill_a, skill_b):
        s = SKILLS[skill] if isinstance(skill, str) else skill
        bots.append({'aim': AimModel(s, Pcg32(rng.next_u32()), yaw=rng.uniform(-60, 60)), 'fire': BurstFire(s), 'hp': hp,
                     'phase': rng.uniform(0, 6.28)})
    t = 0.0
    while t < limit:
        t += dt; hits = [0, 0]
        for i, bot in enumerate(bots):
            other = bots[1 - i]
            target_yaw = 4.0 * math.sin(other['phase'] + t * strafe_deg_per_s / 4.0)        # the opponent strafes
            bot['aim'].update('enemy', target_yaw, 0.0, strafe_deg_per_s, dt)
            on = bot['aim'].ready_to_fire(target_yaw, 0.0, 3.0)
            if bot['fire'].update(on, dt) and bot['aim'].off_target(target_yaw, 0.0) <= half_angle: hits[i] += 1
        bots[1]['hp'] -= hits[0] * damage; bots[0]['hp'] -= hits[1] * damage
        dead = [b['hp'] <= 0 for b in bots]
        if any(dead): return 'draw' if all(dead) else ('b' if dead[0] else 'a')
    return 'draw'

def duel_table(n=300):
    names = list(SKILLS); rows = {}
    for a in names:
        for b in names:
            r = [duel(a, b, seed) for seed in range(n)]
            rows[(a, b)] = (r.count('a') / n, r.count('draw') / n)
    return rows

def matchmaking(players_per_minute, minutes=120, seed=1, size=2):
    """Players arrive at random with ratings around 1500 +- 300. Returns (mean wait s, 95th percentile
    wait s, mean rating gap, share of matches with a predicted win chance above 65%)."""
    rng = Pcg32(seed); queue, waits, gaps, lopsided, ratings, uid = [], [], [], 0, {}, 0
    for second in range(minutes * 60):
        arrivals = players_per_minute / 60
        while rng.random() < arrivals:
            arrivals -= 1; uid += 1
            g = sum(rng.random() for _ in range(12)) - 6                                   # about normal(0, 1)
            ratings[uid] = 1500 + 300 * g; queue.append((uid, ratings[uid], second))
        joined = {p[0]: p[2] for p in queue}
        matches, queue = make_matches(queue, second, size)
        for m in matches:
            rs = sorted(ratings[p] for p in m); gaps.append(rs[-1] - rs[0]); waits += [second - joined[p] for p in m]
            lopsided += elo_expected(rs[-1], rs[0]) > 0.65
    waits.sort()
    return (sum(waits) / len(waits), waits[int(len(waits) * 0.95)], sum(gaps) / len(gaps), lopsided / len(gaps))

if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else ''
    if mode == 'duels':
        table = duel_table(int(sys.argv[2]) if len(sys.argv) > 2 else 300)
        print('row beats column (win share, rest are losses or draws)')
        print('        ' + ''.join(f'{b:>9}' for b in SKILLS))
        for a in SKILLS: print(f'{a:>8}' + ''.join(f'{table[(a, b)][0]:>9.0%}' for b in SKILLS))
    elif mode == 'matchmaking':
        print('players/min  mean wait  95% wait  mean gap  lopsided')
        for rate in (2, 6, 20, 60, 200):
            w, w95, gap, bad = matchmaking(rate)
            print(f'{rate:>11} {w:>9.1f}s {w95:>8.0f}s {gap:>9.0f} {bad:>9.0%}')
    else: print(__doc__)
