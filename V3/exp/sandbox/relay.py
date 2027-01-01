#!/usr/bin/env python3
"""mti-v3-relay: unix socket -> 127.0.0.1:PORT relay for the V3 referees (ports 8810-8829 only), so that sandboxed
subjects (network namespace with loopback only) can reach exactly the referee port(s) bound into their sandbox.
Sockets: $XDG_RUNTIME_DIR/mti-v3/ref-<port>.sock (mode 0600, owner only).  systemd user unit mti-v3-relay.
"""
import os
import socket
import threading

PORTS = list(range(8810, 8830)) + [8806]   # 8806 = P2e hydrofoil referee (author decision: HF full task in the V3 sandbox)
DIR = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/run/user/%d" % os.getuid()), "mti-v3")


def pump(a, b):
    try:
        while True:
            d = a.recv(65536)
            if not d:
                break
            b.sendall(d)
    except OSError:
        pass
    finally:
        for s in (a, b):
            try:
                s.shutdown(socket.SHUT_WR)
            except OSError:
                pass


def handle(c, port):
    try:
        t = socket.create_connection(("127.0.0.1", port), timeout=10)
        t.settimeout(None)
    except OSError:
        c.close()
        return
    th = threading.Thread(target=pump, args=(t, c), daemon=True)
    th.start()
    pump(c, t)
    th.join(600)
    c.close()
    t.close()


def serve(port):
    p = os.path.join(DIR, "ref-%d.sock" % port)
    if os.path.exists(p):
        os.unlink(p)
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.bind(p)
    os.chmod(p, 0o600)
    s.listen(64)
    while True:
        c, _ = s.accept()
        threading.Thread(target=handle, args=(c, port), daemon=True).start()


def main():
    os.makedirs(DIR, mode=0o700, exist_ok=True)
    ths = [threading.Thread(target=serve, args=(p,), daemon=True) for p in PORTS]
    for t in ths:
        t.start()
    print("relay up:", DIR, flush=True)
    for t in ths:
        t.join()


if __name__ == "__main__":
    main()
