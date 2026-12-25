# Multiplayer beyond the wire

netcode.md covers state replication. This file covers everything around it.
Code in backticks: `scripts/game_online.py`. Godot: skill godot-gltf (`net_session.gd`, `net_player.gd`).

## Decide first
| Question | Options | Consequence |
|---|---|---|
| Who is the authority? | dedicated server / player host (listen server) / peer to peer / distributed authority | cheating resistance, hosting cost, host advantage |
| How many players, how fast? | 2-4 co-op, 8-16 arena, 60-100 battle royale, MMO | tick rate, interest management, server size |
| Session shape | drop-in co-op, matches, persistent world | join-in-progress, reconnect, persistence |
| Platforms | PC, console, mobile, web | transport, cross-play, certification rules |
| Competitive? | ranked or casual | anti-cheat, matchmaking quality, replays |

Player-hosted is cheap and fine for co-op with friends. Anything ranked, with strangers, or
with an economy needs servers you control.

## Session flow
login -> party -> matchmaking or server browser -> lobby (ready check, map vote) -> load ->
countdown -> match -> results -> back to lobby or requeue.
Every step needs a timeout, a cancel path and a rejoin path. Build reconnect early:
keep a disconnected player's slot for 30-120 s and resync from a full snapshot.
Join in progress = the same full-snapshot path. Host migration (player-hosted games): pick the
next host by connection quality, transfer authority, replay from the last agreed state.

## Matchmaking
- Rating: Elo as a baseline (`elo_update`); Glicko-2 or TrueSkill-style systems track
  uncertainty and handle teams. Hide the raw number; show ranks.
- Search: start with a narrow rating window and widen with waiting time (`search_window`,
  `make_matches`). Also match on region or measured ping, party size, platform or input device.
- Teams: balance rating sums (`balance_teams`), split parties fairly, avoid stacking.
- Fill with bots when the queue is thin (see bots.md) and say so.
- Measure: queue time, match quality (predicted win chance near 50%), ping, early quits.
- Simulated with the default window (`python3 scripts/simulate.py matchmaking`, 1v1, ratings 1500 +- 300):

  | Players joining per minute | Mean wait | 95% wait | Mean rating gap | Matches above 65% win chance |
  |---|---|---|---|---|
  | 2 | 37 s | 137 s | 154 | 59% |
  | 20 | 9 s | 30 s | 82 | 27% |
  | 200 | 2 s | 7 s | 34 | 2% |

  Small populations get fast but lopsided matches with these defaults: lower `growth` to trade
  waiting time for fairness, or fill with bots. Rerun with your own population and team size.

## Servers
- One process per match, headless build, fixed tick, no rendering. Measure CPU per match at
  full player count: it sets cost per player.
- Orchestration: a fleet manager starts and stops processes with demand (Agones on Kubernetes,
  or a managed game-server host). Regions near players; pick the region by measured ping.
- Server browser games: heartbeat to a master list; let communities run their own servers.
- Peer to peer needs NAT traversal (STUN), a relay fallback (TURN or the platform's relay) and
  hides nobody's IP address unless relayed.
- Backend services (accounts, friends, parties, lobbies, leaderboards, cloud saves, voice):
  platform SDKs (Steamworks, Epic Online Services, console services) or backends such as
  Nakama, PlayFab, Unity Gaming Services. Wrap them behind your own interface.

## Cheating and abuse
- The server decides everything that matters: movement (speed, input rate: one input per tick,
  see `net_player.gd`), hits, cooldowns, inventory, currency.
- Send clients only what they need (`InterestGrid`): wallhacks cannot show what was never sent.
- Validate every packet: lengths, ranges, types, rates (`BitReader` raises on overrun,
  `TokenBucket`). A malformed packet must never crash or stall the server.
- Lag compensation is bounded (`rewind_time`); log shots that depend on extreme rewinds.
- Detect statistically (impossible reaction times, aim snaps), review, then act; ban in waves.
- Client anti-cheat software is a deterrent, not a guarantee, and has platform implications.
- Text and voice chat need mute, block and report from day one; follow each platform's rules.

## Persistence and economy
Server-side only, transactional, idempotent (a retried request must not grant twice), with an
audit log. Never accept a balance or an item from a client.

## Design for latency
- Favour mechanics that tolerate 50-150 ms: projectiles over instant hits at long range,
  wind-up animations before effects, client-side cosmetic feedback with server confirmation.
- "Favor the shooter" feels fair to the attacker and unfair behind cover: cap it.
- Show ping and packet loss; explain deaths (kill cam or damage log).
- Co-op against AI hides latency best; fighting games need rollback.

## Testing
- `NetSim` in unit tests: every netcode feature runs under latency, jitter, loss and duplication.
- Real conditions: OS-level tools (`tc netem` on Linux, Clumsy on Windows, Network Link
  Conditioner on macOS) at 150 ms, 30 ms jitter, 3% loss.
- Bots as clients for load tests at full player count before every playtest.
- Soak tests overnight; watch memory, tick time percentiles and bandwidth per client.
- Record inputs and state checksums (`state_checksum`) for replays and desync hunting.
