#!/usr/bin/env python3
"""UDP proxy that adds delay, jitter and packet loss in both directions, for testing netcode
between real game processes on one machine. Stdlib only.
usage: python3 lag_proxy.py LISTEN_PORT SERVER_PORT [--delay-ms 75] [--jitter-ms 20] [--loss 0.03] [--seed 1]
Clients connect to 127.0.0.1:LISTEN_PORT instead of the server's port. Stop it with Ctrl+C or SIGTERM;
it then prints how many packets it forwarded and dropped."""
import argparse, heapq, random, selectors, signal, socket, time

def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('listen', type=int); ap.add_argument('server', type=int)
    ap.add_argument('--delay-ms', type=float, default=75.0); ap.add_argument('--jitter-ms', type=float, default=20.0)
    ap.add_argument('--loss', type=float, default=0.03); ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args()
    rng = random.Random(a.seed); selector = selectors.DefaultSelector()
    front = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); front.bind(('127.0.0.1', a.listen)); front.setblocking(False)
    selector.register(front, selectors.EVENT_READ, None)
    towards_server = {}                      # client address -> socket used for that client's traffic
    pending, counter, forwarded, dropped = [], 0, 0, 0
    running = [True]
    for sig in (signal.SIGTERM, signal.SIGINT): signal.signal(sig, lambda *_: running.__setitem__(0, False))
    while running[0]:
        timeout = min(max(pending[0][0] - time.monotonic(), 0.0), 0.05) if pending else 0.05
        for key, _ in selector.select(timeout):
            try: data, sender = key.fileobj.recvfrom(65535)
            except OSError: continue
            if key.data is None:             # a client's packet: relay to the server
                if sender not in towards_server:
                    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.setblocking(False)
                    towards_server[sender] = s; selector.register(s, selectors.EVENT_READ, sender)
                out, target = towards_server[sender], ('127.0.0.1', a.server)
            else:                            # the server's reply: back to that client
                out, target = front, key.data
            if rng.random() < a.loss: dropped += 1; continue
            counter += 1
            due = time.monotonic() + max(a.delay_ms + rng.uniform(-a.jitter_ms, a.jitter_ms), 0.0) / 1000.0
            heapq.heappush(pending, (due, counter, out, data, target))
        now = time.monotonic()
        while pending and pending[0][0] <= now:
            _, _, out, data, target = heapq.heappop(pending)
            try: out.sendto(data, target); forwarded += 1
            except OSError: pass
    print(f'LAG_PROXY delay={a.delay_ms:g}ms jitter={a.jitter_ms:g}ms loss={a.loss:g} forwarded={forwarded} dropped={dropped}', flush=True)

if __name__ == '__main__': main()
