# Netcode

Functions in backticks: `scripts/game_core.py` (`reconcile`, `History`), `scripts/game_systems.py`
(quantizing, clock, bandwidth) and `scripts/game_online.py` (packets, rollback, relevance).
Sessions, matchmaking, servers, anti-cheat: multiplayer.md. Engine network stacks: engines.md.

| Model | For | Cost |
|---|---|---|
| Authoritative server + prediction + interpolation | shooters, action | server hosting, lag compensation |
| Rollback (GGPO style) | fighting, few players | determinism, resimulation budget |
| Deterministic lockstep | RTS, many units | determinism, input delay |
| Relayed / host authority | co-op, casual | host advantage, host migration |
| Turn or event based | cards, strategy | simplest |

## Shooter recipe
1. Server owns state and runs a fixed tick (30-60 Hz; 20-30 Hz snapshots to clients are common).
2. Clients send inputs with sequence numbers, several per packet so one lost packet costs nothing.
3. The client predicts its own movement at once; on each snapshot it rewinds to the server
   state and replays unacknowledged inputs (`reconcile`). Smooth small corrections visually.
4. Other players are drawn in the past, interpolated between snapshots (`History`,
   `interpolation_delay`: usually two snapshot intervals plus jitter).
5. Hits: the server rewinds targets to what the shooter saw (shooter's time minus latency and
   interpolation delay), capped at about 200 ms so high-ping players cannot shoot far into the past.
6. Never trust the client: validate speed, fire rate, ammo, line of sight; rate-limit commands
   (`TokenBucket`); do not send enemies the client cannot see.

## Packets
- Reliability without TCP: each packet header carries its sequence number, the newest sequence
  received and a 32-bit ack field (`AckTracker`, wrap-safe compare `seq_newer`). On ack, the
  sender knows which snapshot the receiver has (the delta baseline) and which events to resend.
- Inputs lost beyond the redundancy window are skipped, never waited for: the server accepts
  any newer sequence and the client reconciles. Waiting stalls the player.
- Pack bits, not bytes (`BitWriter`, `BitReader`); a reader must fail safely on short packets.
- Too much to send: `PriorityAccumulator` sends the most important entities each tick and lets
  the rest catch up later. Relevance by area: `InterestGrid`.
- Size the interpolation delay from measured arrival jitter (`JitterBuffer`).

## Time
Estimate the clock offset with request/response timestamps (`clock_offset`), keep the samples
with the smallest round trip, and adjust the client clock gradually. Run the client slightly
ahead of the server so inputs arrive just before the tick that needs them.

## Bandwidth
- Quantize: positions to a known range and precision (`quantize`), rotations as smallest-three
  (`quat_pack`: 32 bits instead of 128), velocities coarser than positions.
- Delta-encode against the last snapshot the client acknowledged (`delta_encode`).
- Interest management: send what is near, visible or important; update far entities less often.
- Estimate early: `bandwidth_kbps(entities, bits_per_entity, snapshot_hz)`. Keep packets under
  about 1200 bytes to avoid fragmentation.

## Transport
| Transport | Where | Note |
|---|---|---|
| UDP with own reliability layer (ENet, GameNetworkingSockets, yojimbo) | native | per-message choice: unreliable for state, reliable-ordered for events |
| WebRTC data channels | browsers, peer to peer | needs signalling and STUN/TURN servers |
| WebTransport | browsers to server | unreliable datagrams over HTTP/3; check browser support |
| WebSocket | browsers | TCP: one lost packet delays everything behind it; fine for slow-paced games |

State (positions) goes unreliable: the next snapshot replaces it. Events (hit, death, chat) go reliable.

## Rollback and lockstep
Need a fully deterministic simulation: fixed tick, fixed-point or carefully identical floating
point, seeded randomness, ordered iteration. Send inputs only. Rollback keeps recent states,
resimulates when a late input arrives, and hides corrections; budget for resimulating about
8 frames within one frame. Detect desyncs by exchanging state checksums (`state_checksum`).
`RollbackSession` is the core loop: predict remote input by repeating the last one, restore and
resimulate when the real input differs, refuse inputs older than the window.

## Godot and web notes
- Godot: high-level multiplayer with `MultiplayerSpawner` and `MultiplayerSynchronizer`, RPCs
  with `@rpc`; transports ENet, WebSocket and WebRTC. Prediction, reconciliation and lag
  compensation are not built in. Skill godot-gltf ships `net_player.gd`, `net_spawner.gd` and
  `remote_interpolator.gd`: prediction, reconciliation, a server input buffer, fixed-rate snapshots
  and interpolation, tested between several Godot processes under lag.
- Browser games: an authoritative Node or native server with WebSocket is the simple start;
  move to WebTransport or WebRTC when head-of-line blocking hurts.

## Operations
Dedicated servers per region, matchmaking by latency, reconnect to a running match, protocol
version check on connect, server-side logging of suspicious input. Test with artificial
latency (100-200 ms), jitter and 2-5% loss from the first week, not at the end.
