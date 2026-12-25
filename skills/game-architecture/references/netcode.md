# Netcode

| Model | For | Cost |
|---|---|---|
| Authoritative server + prediction + interpolation | shooters, action | server hosting, lag compensation |
| Rollback (GGPO style) | fighting, few players | determinism, resimulation budget |
| Deterministic lockstep | RTS | determinism, input delay |
| Turn / event based | cards, strategy | simplest |

Shooter recipe
1. Server owns state; clients send inputs with sequence numbers.
2. Client predicts its own movement; on a snapshot, `reconcile` (replay unacknowledged inputs).
3. Other players rendered about two snapshots in the past, interpolated.
4. Hits: server rewinds targets to the shooter's view time (`History`), capped (e.g. 200 ms).
5. UDP with own reliability per message class, or WebRTC / WebTransport in browsers.
6. Delta-compressed, quantized snapshots; interest management by distance and visibility.
7. Never trust the client: validate speed, fire rate, line of sight; do not send hidden enemies.
8. Test with added latency, jitter and loss from the first week.
